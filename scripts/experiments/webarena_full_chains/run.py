"""Durable capacity gate and one ten-chain wave per Shopping task."""
import argparse
import fcntl
import multiprocessing as mp
import os
import signal
import sys
import tempfile
import time
import traceback
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from ..webarena_shopping_rsi import harness
from ..webarena_shopping_rsi.artifacts import digest, now, read, records, write
from ..webarena_shopping_rsi.native import Model
from ..webarena_shopping_queue.worker import setup_timeout
from ..webarena_parallel_chains.extractor_model import ChatGPTExtractorModel
from .capacity import probe
from .chain import Chain, lane_integration
from .completion import is_complete, reconcile_finished
from .protocol import schedule_limits, shopping_tasks, validate_manifest
from .recovery import archive_marker
from .scoring import MODEL


def child(fn, log, args):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    with log.open("a", buffering=1) as stream:
        os.dup2(stream.fileno(),1)
        os.dup2(stream.fileno(),2)
        try:
            fn(*args)
        except BaseException:
            traceback.print_exc()
            sys.exit(1)


def wave(ctx, jobs, timeout):
    running = []
    try:
        for fn, log, args in jobs:
            proc=ctx.Process(target=child,args=(fn,log,args))
            proc.start()
            running.append(proc)
        end=time.monotonic()+timeout
        for proc in running:
            proc.join(max(0,end-time.monotonic()))
        return [p.exitcode for p in running]
    finally:
        for proc in running:
            if proc.is_alive():
                proc.terminate()
                proc.join(5)
                if proc.is_alive(): proc.kill(); proc.join()


def block(root, reason, attempts):
    write(root/"blocker.json",{"at":now(),"reason":reason,"attempts":attempts,"continuing":False})
    write(root/"capacity-blocked.json",{"at":now(),"reason":reason})


def run_chain(root, manifest, model, integration, args, task, repeat, reset_slots, gpt_slots, lane=None):
    chain=Chain(root,manifest,model,integration,args,task,repeat,reset_slots,gpt_slots,lane)
    with (chain.guest/"experiment.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            with lane_integration(integration,args.shopping_url,chain.port):
                chain.run()
        except Exception as exc:
            traceback.print_exc()
            chain.errors["worker"] = f"{type(exc).__name__}: {str(exc)[:600]}"

        chain.finish()


def preflight(root, manifest, model, ctx):
    if (root/"capacity.json").exists() and read(root/"capacity.json").get("status")=="passed":
        return True
    attempts=[]
    for trial in range(2):
        directory=root/"capacity"/str(time.time_ns())
        directory.mkdir(parents=True)
        slots=ctx.Semaphore(2)
        jobs=[(probe,directory/f"lane-{i}.log",(root,directory,i,model,slots)) for i in range(10)]
        codes=wave(ctx,jobs,1200)
        if codes==[0]*10:
            ready=[read(p) for p in directory.glob("ready-*.json")]
            requests=[records(directory/f"probe-{i}/requests.jsonl")[0] for i in range(10)]
            starts=[datetime.fromisoformat(c["time"]).timestamp() for c in requests]
            overlap=min(t+c["seconds"] for t,c in zip(starts,requests))-max(starts)
            if len({r["session"] for r in ready})==10 and overlap>0:
                write(root/"capacity.json",{"at":now(),"status":"passed","width":10,
                       "evidence":str(directory),"overlap_seconds":overlap,
                       "reason":"Ten authenticated, isolated browser sessions and overlapping native requests"})
                return True
        reasons=[read(p)["reason"] for p in directory.glob("error-*.json")]
        attempts.append({"directory":str(directory),"exits":codes,"errors":reasons[:3]})
        if trial==0: time.sleep(20)
    reason="Ten-way browser and native inference capacity test failed"
    write(root/"capacity.json",{"at":now(),"status":"failed","width":10,"reason":reason,"evidence":attempts})
    block(root,reason,attempts)
    return False


def next_task(states, prefer_retry, current):
    """Alternate due recoveries with first visits. Oldest due retry goes first."""
    due = [tid for tid, state in states.items() if (state.get("next_retry_at") or 0) <= current]
    retries = [tid for tid in due if states[tid]["started"]]
    fresh = [tid for tid in due if not states[tid]["started"]]
    if retries and (prefer_retry or not fresh):
        return min(retries, key=lambda tid: (states[tid].get("next_retry_at") or 0, tid))
    return fresh[0] if fresh else None


def pending_slots(case, roles, width):
    return [n for n in range(1, width+1) if not is_complete(case/f"chain-{n:02}", roles)]


def run_queue(root, manifest, tasks, model, integration, args, ctx, progress):
    width, concurrency = schedule_limits(root, manifest)
    roles = manifest["roles"]
    states = {}
    schedule = root/"scheduler.json"
    for tid in tasks:
        case = root/f"task-{tid}"
        pending = pending_slots(case, roles, width)
        if not pending:
            continue
        path = case/"retry-state.json"
        state = read(path) if path.exists() else {"attempts": 0, "next_retry_at": None}
        state.update(started=any(case.glob("chain-*")), complete_chains=width-len(pending))
        states[tid] = state
    prefer = read(schedule)["prefer_retry"] if schedule.exists() else True
    while states:
        candidates = states.copy()
        batch = []
        for _ in range(concurrency // width):
            tid = next_task(candidates, prefer, time.time())
            if tid is None:
                break
            batch.append(tid)
            prefer = not candidates.pop(tid)["started"]
        if not batch:
            due = min(s["next_retry_at"] for s in states.values())
            progress("waiting for deferred chain retries", next_retry_at=due)
            time.sleep(max(1, min(60, due-time.time())))
            continue
        write(schedule, {"prefer_retry": prefer})
        reset_slots, gpt_slots = ctx.Semaphore(2), ctx.Semaphore(3)
        jobs = []
        assignments = {}
        for group, tid in enumerate(batch):
            case = root/f"task-{tid}"
            case.mkdir(exist_ok=True)
            pending = pending_slots(case, roles, width)
            if not pending:
                del states[tid]
                continue
            state = states[tid]
            state.update(attempts=state["attempts"]+1, last_attempt_at=now(), started=True,
                         complete_chains=width-len(pending), next_retry_at=None)
            write(case/"retry-state.json", state)
            assignments[tid] = pending
            for slot in pending:
                folder = case/f"chain-{slot:02}"
                folder.mkdir(exist_ok=True)
                archive_marker(folder)
                lane = group*width + slot-1
                jobs.append((run_chain, folder/"worker.log",
                             (root, manifest, model, integration, args, tasks[tid], slot, reset_slots, gpt_slots, lane)))
        if not jobs:
            continue
        progress("running chains with sequential retries", tasks=list(assignments), slots=assignments,
                 active_chains=len(jobs), max_active_chains=concurrency)
        exits = iter(wave(ctx, jobs, 8*3600))
        for tid, pending in assignments.items():
            state = states[tid]
            case = root/f"task-{tid}"
            incomplete = pending_slots(case, roles, width)
            errors = []
            for slot, code in zip(pending, exits):
                if slot not in incomplete:
                    continue
                folder = case/f"chain-{slot:02}"
                marker = folder/"chain.json"
                if not marker.exists() or read(marker).get("status") != "blocked":
                    archive_marker(folder)
                    reason = "Worker exceeded the wave deadline" if code is None else f"Worker exit {code}, missing valid completion"
                    write(marker, {"at": now(), "status": "blocked", "reason": reason, "log": str(folder/"worker.log")})
                errors.append(dict(read(marker), chain=slot))
            state.update(complete_chains=width-len(incomplete), next_retry_at=None)
            if incomplete:
                stalled = (state.get("stalled_waves", 0)+1) if len(incomplete) == len(pending) else 0
                state.update(stalled_waves=stalled, next_retry_at=time.time()+min(1800, 60*2**min(stalled, 5)))
                write(case/"blockers.json", errors)
                write(root/"blocker.json", {"at": now(), "reason": f"{len(incomplete)} chain(s) blocked on task {tid}",
                                            "attempts": str(case/"blockers.json"), "continuing": True})
            else:
                del states[tid]
            write(case/"retry-state.json", state)
    if any(pending_slots(root/f"task-{tid}", roles, width) for tid in tasks):
        raise RuntimeError("Final chain reconciliation failed")
    write(root/"finished.json", {"at": now(), "complete_chains": len(tasks)*width, "terminal_chains": len(tasks)*width})
    progress("finished")


def main(root):
    manifest=read(root/"manifest.json")
    validate_manifest(manifest)
    args=SimpleNamespace(**manifest["settings"])
    catalog=Path(args.reasoning_bank)/"third_party/webarena/test.raw.json"
    tasks=shopping_tasks(catalog)
    if list(tasks)!=manifest["tasks"] or len(tasks)!=187 or digest(catalog)!=manifest["catalog_sha256"]:
        raise ValueError("Pinned task catalog changed")
    if (root/"finished.json").is_file():
        reconcile_finished(root)
        if (root/"finished.json").is_file():
            return
    ChatGPTExtractorModel(MODEL)
    ctx=mp.get_context("fork")
    def progress(phase, **extra):
        write(root/"progress.json",dict(at=now(),started_at=manifest["start"],phase=phase,**extra))
    with tempfile.TemporaryDirectory() as tmp:
        integration=harness.runtime(Path(args.reasoning_bank),Path(tmp),args.shopping_url,record_dom_evidence=True)
        setup_timeout(integration)
        model=Model(args.memt_url,Path(args.checkpoint),Path(args.state_dir),args.request_timeout)
        if model.identity!=manifest["checkpoint_identity"]:
            raise ValueError("Checkpoint identity changed")
        progress("validating ten isolated browsers and MemT sessions")
        if (root/"schedule-amendment.json").exists() and not (root/"capacity.json").is_file():
            raise ValueError("Amended run requires its verified capacity receipt")
        if (root/"schedule-amendment.json").exists() and read(root/"capacity.json").get("status") != "passed":
            raise ValueError("Original capacity check did not pass")
        if not preflight(root,manifest,model,ctx): return
        run_queue(root, manifest, tasks, model, integration, args, ctx, progress)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    os.umask(0o077)
    main(parser.parse_args().root.resolve())
