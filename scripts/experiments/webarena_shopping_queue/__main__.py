"""GB10 user-service controller for a verified smoke gate and 187-task run."""
import argparse
import fcntl
import hashlib
import math
import os
import subprocess
import sys
import time
from pathlib import Path

from scripts.experiments.webarena_shopping_rsi.artifacts import ARMS, digest, now, read, write
from scripts.experiments.webarena_shopping_rsi.report import report
from scripts.experiments.webarena_shopping_rsi.reset import qmp
from .mail import enqueue, flush
from .run import counts, gate, initialize, stages
from .worker import work


def stats_text(c):
    eta=c["estimated_hours_remaining"]
    duration="pending a completed case" if eta is None else f"about {eta:.1f} hours"
    return (f"Processed {c['processed']}/187 tasks. {c['complete']} complete, {c['blocked']} blocked, "
            f"{c['remaining']} remaining. Estimated time remaining: {duration}. "
            "The estimate uses completed task wall times on this GB10.")


def scores_text(summary):
    lines=[]
    for arm in ("source_no_lessons",*ARMS):
        rows=[r for r in summary["rows"] if r["condition"]==arm]
        scores=[r["reward"] for r in rows if r["reward"] is not None]
        mean=f"{sum(scores)/len(scores):.3f}" if scores else "unavailable"
        unavailable=sum(r["status"]=="unavailable" for r in rows)
        invalid=sum(r["status"]=="infrastructure_invalid" for r in rows)
        unrun=sum(r["status"]=="not_run" for r in rows)
        lines.append(f"{arm}: mean official reward {mean}, scored {len(scores)} including {scores.count(0)} zero rewards. "
                     f"Missing {len(rows)-len(scores)} (unavailable {unavailable}, invalid {invalid}, unrun {unrun}).")
    for key, pair in summary["pairs"].items():
        delta=pair["mean_delta"]
        mean=f"{delta:.3f}" if delta is not None else "unavailable"
        lines.append(f"{key}: mean difference {mean}, {pair['n']} complete pairs, "
                     f"{pair['wins']} wins, {pair['losses']} losses, {pair['ties']} ties, "
                     f"{pair['missing_or_invalid']} missing or invalid pairs.")
    return "\n".join(lines)


def status(root,current=None):
    state=counts(root)
    write(root/"status.json",dict(state,at=now(),current_task=current))
    lines=["# WebArena Shopping progress","",stats_text(state),""]
    if current is not None:
        lines.append(f"Current task: {current}.")
    for case in state["failures"]:
        for issue in case["failures"]:
            lines.append(f"- Task {case['task']} {issue['stage']}: {issue['error']}")
    (root/"STATUS.md").write_text("\n".join(lines)+"\n")
    return state


def notify(a,key,title,body):
    enqueue(a.root,key,title,body,a.recipient)
    flush(a.root)


def issue(a,key,reason,attempts,continuing):
    state=status(a.root)
    notify(a,"block-"+key,f"Blocker: {key}",f"{reason}\n\nDebugging: {attempts}\n\n"
           f"{continuing}\n{stats_text(state)}\nGB10 status: {a.root/'STATUS.md'}")


def ensure_guest(a):
    storefront=a.root.parent/"deps/storefront"
    monitor=storefront/"monitor.sock"
    try:
        qmp(monitor,17872)
    except (OSError,TimeoutError):
        active=subprocess.run(["systemctl","--user","is-active","--quiet","webarena-shopping-rsi.service"])
        if active.returncode:
            subprocess.run(["systemctl","--user","reset-failed","webarena-shopping-rsi.service"],capture_output=True)
            subprocess.run(["systemd-run","--user","--unit=webarena-shopping-rsi","--working-directory="+str(storefront),
                            "/bin/bash",str(Path(__file__).resolve().parents[1]/"webarena_shopping_rsi/serve-guest.sh"),
                            "17872",str(monitor)],check=True)
        for _ in range(12):
            time.sleep(5)
            try:
                qmp(monitor,17872)
                return
            except OSError:
                pass
        raise RuntimeError("The private storefront monitor is unavailable after a service check")


def shared_health(a):
    from memt_sglang.client import NativeClient
    from scripts.experiments.webarena_shopping_rsi.reset import Store
    import requests
    ensure_guest(a)
    m=read(a.root/"manifest.json")
    config=m["settings"]
    client=NativeClient(config["memt_url"],api_key=os.environ.get("MEMT_API_KEY"),timeout=35)
    if client.capabilities().get("snapshot_identity")!=m["checkpoint_identity"]:
        raise ValueError("Native model identity mismatch")
    site=Store(config["shopping_url"],Path(config["qmp"]),Path(config["baseline"]))
    if site.check()["baseline_id"]!=m["baseline_id"]:
        raise ValueError("Verified storefront baseline mismatch")
    response=requests.get(site.url+"/customer/account/login/",timeout=80)
    if not response.ok or "Customer Login" not in response.text:
        raise ValueError("Magento login page is unavailable")


def worker(a,tid,run_root=None):
    run_root = run_root or a.root
    cmd=[sys.executable,"-u","-m","scripts.experiments.webarena_shopping_queue",
         "--root",str(run_root),"--smoke",str(a.smoke),"--recipient",a.recipient,"--task",str(tid)]
    log_folder=run_root/"logs"
    log_folder.mkdir(exist_ok=True)
    with (log_folder/f"{tid}.log").open("a") as log:
        return subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=10800).returncode


def finish_smoke(a):
    smoke=a.smoke
    manifest=read(smoke/"manifest.json")
    for t in manifest["selection"]["selected"]:
        tid=t["task_id"]
        while not all((p/"complete.json").is_file() for p in stages(smoke,tid)):
            # The original CLI and recovery workers both own the VM exclusively.
            # Close the probe lock before the worker acquires it.
            with (Path(manifest["settings"]["qmp"]).parent/"experiment.lock").open("a") as lock:
                try:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    time.sleep(10)
                    continue
            if all((p/"complete.json").is_file() for p in stages(smoke,tid)):
                break
            case=smoke/"cases"/f"{tid}.json"
            if case.is_file() and read(case)["status"]=="blocked":
                detail=read(case)["failures"]
                issue(a,f"smoke-{tid}",str(detail),"Checked retained source, lesson and retry receipts.",
                      "Independent remaining smoke tasks continue. The 187-task run waits for the smoke gate.")
                break
            ensure_guest(a)
            if worker(a,tid,smoke):
                raise RuntimeError(f"Smoke worker {tid} failed; inspect {smoke/'logs'/f'{tid}.log'}")
    report(smoke)
    return gate(smoke)


def controller(a):
    root,smoke=a.root,a.smoke
    root.mkdir(parents=True,exist_ok=True)
    with (root/"queue.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            accepted=finish_smoke(a)
        except Exception as exc:
            issue(a,"smoke-gate",str(exc),"Checked the three cases, retried recoverable stages and verified the available receipts.",
                  "The full run is waiting at the smoke gate.")
            raise
        if not (root/"smoke-gate.json").exists():
            write(root/"smoke-gate.json",accepted)
        source=read(smoke/"manifest.json")
        manifest=initialize(root,smoke,accepted,Path(source["settings"]["reasoning_bank"])/"third_party/webarena/test.raw.json")
        state=status(root)
        sm=read(smoke/"summary.json")
        rows="\n".join(f"Task {c['task']}: "+", ".join(f"{k}={v['reward'] if v['reward'] is not None else 'missing'}"
                      for k,v in c["scores"].items()) for c in accepted["cases"])
        interrupted=len(list((smoke/"interrupted").rglob("failure.json")))
        notify(a,"smoke","Smoke complete",f"All 12 browser episodes completed on three tasks. "
               f"{interrupted} interrupted infrastructure starts were archived and recovered. "
               "The verified database resets, lesson identity, restores and read-only audits passed.\n"
               f"{rows}\n{scores_text(sm)}\n\n{stats_text(state)}\n"
               "The three smoke cases are included in the full cohort. Paid fuzzy scores are unavailable.\n"
               f"Smoke report on GB10: {smoke/'REPORT.md'}\nFull run status: {root/'STATUS.md'}")
        for task in manifest["selection"]["selected"]:
            tid=task["task_id"]
            case=root/"cases"/f"{tid}.json"
            if not case.exists():
                status(root,tid)
                tries=0
                while not case.exists():
                    try:
                        ensure_guest(a)
                        code=worker(a,tid)
                        if code or not case.exists():
                            raise RuntimeError(f"Worker exited {code}; inspect {root/'logs'/f'{tid}.log'}")
                    except Exception as exc:
                        tries+=1
                        if tries>=2:
                            try:
                                shared_health(a)
                            except Exception as health_error:
                                issue(a,f"service-{tid}",str(health_error),
                                      "Retried the worker and checked the native service, VM monitor, baseline and Magento login.",
                                      "Shared service recovery continues automatically. Other tasks wait for equivalent conditions.")
                            else:
                                write(case,{"task":tid,"status":"blocked","seconds":0,"finished":now(),
                                      "evidence":{},"failures":[{"stage":"worker","error":str(exc),
                                      "attempts":tries,"debug":"Shared infrastructure is healthy. Preserved worker logs and checkpoints."}]})
                                break
                        time.sleep(min(15*tries,180))
            state=status(root)
            record=read(case)
            if record["failures"]:
                detail="\n".join(f"{f['stage']} {f.get('arm') or ''}: {f['error']}\nTried: {f.get('debug','')} "
                                  f"({f.get('attempts')} attempt(s))." for f in record["failures"])
                issue(a,f"task-{tid}",detail,f"Stage evidence: {root/'events'/f'{tid}.jsonl'}",
                      "The queue continues with the remaining tasks.")
            for threshold in (25,50,75):
                if state["processed"]>=math.ceil(187*threshold/100) and not (root/"outbox"/f"p{threshold}.json").exists():
                    summary=report(root)
                    notify(a,f"p{threshold}",f"{threshold}% progress",stats_text(state)+"\n\n"+scores_text(summary)
                           +f"\n\nGB10 report: {root/'REPORT.md'}\nStatus and failures: {root/'STATUS.md'}")
            flush(root)
        summary=report(root)
        state=status(root)
        final=stats_text(state)+"\n\n"+scores_text(summary)
        if state["failures"]:
            final+="\n\nBlocked tasks: "+", ".join(str(c["task"]) for c in state["failures"])
        final+=f"\n\nGB10 report: {root/'REPORT.md'}\nCase-level scores and costs: {root/'summary.csv'}\nStatus: {root/'STATUS.md'}"
        notify(a,"final","Full run complete",final)
        while any(not (root/"mail"/p.name).exists() for p in (root/"outbox").glob("*.json")):
            time.sleep(60)
            flush(root)
        write(root/"finished.json",dict(at=now(),report_sha256=digest(root/"REPORT.md"),processed=state["processed"]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",required=True,type=Path)
    parser.add_argument("--smoke",required=True,type=Path)
    parser.add_argument("--recipient",required=True)
    parser.add_argument("--task",type=int)
    a=parser.parse_args()
    os.umask(0o077)
    if a.task is not None:
        work(a.root,a.task)
    else:
        try:
            controller(a)
        except BlockingIOError:
            raise
        except Exception as exc:
            message=f"{type(exc).__name__}: {exc}"
            name=hashlib.sha256(message.encode()).hexdigest()[:12]
            stamp=a.root/"supervisor-errors"/(name+".json")
            prior=read(stamp) if stamp.exists() else {"occurrences":0}
            write(stamp,{"occurrences":prior["occurrences"]+1,"at":now(),"error":message})
            if prior["occurrences"]>=1 and not (a.root/"outbox/block-smoke-gate.json").exists():
                issue(a,"supervisor-"+name,message,"The user service restarted and rechecked the frozen configuration and checkpoints.",
                      "The service will retry; completed attempts and lessons are preserved.")
            raise


if __name__=="__main__":
    main()
