"""CLI for the bounded Shopping experiment on the local Linux inference host."""
import argparse
import fcntl
import importlib.metadata
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path

from . import harness, lessons
from .artifacts import ARMS, PIN, SOURCE, canonical, digest, identity, now, read, select_tasks, stage, system_text, verify, write
from .native import Model
from .report import report
from .reset import Store

HOME = Path.home()
DEFAULT = HOME / "Documents/WebArenaShopping-RSI"
RUNTIME = Path(os.environ.get("MEMT_RUNTIME_DIR", HOME / ".cache/mem-jiuwen"))
REPO = Path(__file__).resolve().parents[3]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("stage", choices=("preflight","prepare-reset","collect","extract","encode","retry","report","smoke","native-probe"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT)
    parser.add_argument("--reasoning-bank", type=Path, default=DEFAULT/"deps/reasoning-bank")
    parser.add_argument("--checkpoint", type=Path, default=RUNTIME/"checkpoint")
    parser.add_argument("--state-dir", type=Path, default=RUNTIME/"state")
    parser.add_argument("--memt-url", default="http://127.0.0.1:30000")
    parser.add_argument("--shopping-url", default=os.environ.get("WA_SHOPPING", ""))
    parser.add_argument("--qmp", type=Path, default=DEFAULT/"deps/storefront/monitor.sock")
    parser.add_argument("--baseline", type=Path, default=DEFAULT/"deps/storefront/baseline.json")
    parser.add_argument("--tasks", nargs="+", type=int)
    parser.add_argument("--conditions", nargs="+", choices=ARMS, default=list(ARMS))
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--actor-tokens", type=int, default=1024)
    parser.add_argument("--lesson-reserve", type=int, default=3072)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--source-seed", type=int, default=41)
    parser.add_argument("--retry-seed", type=int, default=42)
    parser.add_argument("--request-timeout", type=int, default=180)
    parser.add_argument("--episode-timeout", type=int, default=1200)
    parser.add_argument("--job-timeout", type=int, default=10800)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    a = parser.parse_args()
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", a.run_id)
            or min(a.steps,a.actor_tokens,a.lesson_reserve,a.request_timeout,a.episode_timeout,a.job_timeout) < 1
            or a.source_seed == a.retry_seed or not 0 <= a.temperature <= 2):
        parser.error("Invalid run ID, seeds, temperature, or budget")
    if a.stage == "smoke" and (len(a.tasks or []) > 3 or set(a.conditions) != set(ARMS)):
        parser.error("Smoke covers at most three tasks and requires all three retries")
    return a


@contextmanager
def deadline(seconds: float):
    def expired(*_):
        raise TimeoutError("Experiment deadline exceeded")
    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, expired)
    old, _ = signal.getitimer(signal.ITIMER_REAL)
    start = time.monotonic()
    signal.setitimer(signal.ITIMER_REAL, min(seconds, old) if old else seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        if old:
            signal.setitimer(signal.ITIMER_REAL, max(.001, old - (time.monotonic()-start)))


def probe(model, folder: Path, args) -> None:
    payload = canonical([{"title":"Check the filter","description":"When reviewing a filtered list.",
                          "content":"Verify the active filter before reading the result count."}])
    (folder/"lessons.txt").write_bytes(payload.encode())
    model.encode(payload, folder, "diagnostic")
    receipt = read(folder/"encoding_receipt.json")
    for arm in ARMS:
        out = folder/arm
        out.mkdir()
        with model.reader(out, True, receipt if arm == "tensor_lessons" else None) as session:
            messages = [{"role":"system","content":system_text("Respond in English.", arm, payload)},
                        {"role":"user","content":"Give one brief check for a filtered list."}]
            write(out/"response.json", model.query(session, messages, 48, 0.0, args.retry_seed, out/"requests.jsonl"))


def execute_episode(model, site, integration, out, task, arm, payload, receipt, seed, a, expected_start=None):
    start = time.monotonic()
    with deadline(a.episode_timeout):
        write(out/"reset_receipt.json", site.restore())
        with model.reader(out, True, receipt if arm == "tensor_lessons" else None) as session:
            harness.episode(integration, model, session, out, task, arm, payload if arm == "text_lessons" else None,
                            seed, a, expected_start)
    result = read(out/"result.json")
    write(out/"result.json", dict(result, seconds=time.monotonic()-start, completed=now()))


def run_task(root, manifest, task, index, a, model, site, integration):
    tid = str(task["task_id"])
    inputs = {"manifest": identity(manifest), "task": tid, "config_hash": identity(task)}
    source = root/"source"/tid
    judged = root/"lessons"/tid/"judge"
    extracted = root/"lessons"/tid/"extractor"
    encoded = root/"snapshots"/tid
    if a.stage in ("smoke", "collect"):
        stage(source, dict(inputs, role=SOURCE), a.resume, lambda out: execute_episode(
            model, site, integration, out, task, SOURCE, None, None, a.source_seed, a))
    if a.stage == "collect":
        return
    src = verify(source, identity(dict(inputs, role=SOURCE)))
    ji = dict(inputs, source=identity(src))
    if a.stage in ("smoke","extract"):
        stage(judged, ji, a.resume, lambda out: lessons.judge(model,out,source,task,a.source_seed))
    ei = dict(ji, judge=identity(verify(judged,identity(ji))))
    if a.stage in ("smoke","extract"):
        stage(extracted, ei, a.resume, lambda out: lessons.extract(model,out,judged,task,a.source_seed))
    if a.stage == "extract":
        return
    enc_inputs = dict(inputs, lessons=identity(verify(extracted,identity(ei))))
    payload = (extracted/"lessons.txt").read_bytes().decode("utf-8")
    if canonical(read(extracted/"lessons.json")["items"]) != payload:
        raise ValueError("Frozen lesson representation mismatch")
    if a.stage in ("smoke","encode"):
        stage(encoded,enc_inputs,a.resume,lambda out:model.encode(payload,out,tid))
    if a.stage == "encode":
        return
    snapshot = verify(encoded,identity(enc_inputs))
    receipt = read(encoded/"encoding_receipt.json")
    if receipt["payload_sha256"] != digest(extracted/"lessons.txt"):
        raise ValueError("Tensor/text lesson mismatch")
    order = ARMS[index%3:] + ARMS[:index%3]
    for arm in order:
        if arm in a.conditions:
            stage(root/"retries"/tid/arm/"1",dict(enc_inputs,snapshot=identity(snapshot),arm=arm),
                  a.resume,lambda out:execute_episode(model,site,integration,out,task,arm,payload,receipt,
                                                      a.retry_seed,a,read(source/"browser_start.json")))


def gitrev(path: Path) -> str:
    return subprocess.check_output(["git","-C",path,"rev-parse","HEAD"],text=True).strip()


def checkpoint_receipts(checkpoint: Path) -> dict:
    files = {}
    for weights in sorted(checkpoint.glob("*.safetensors")):
        record = {"bytes": weights.stat().st_size, "mtime_ns": weights.stat().st_mtime_ns}
        metadata = checkpoint/".cache/huggingface/download"/(weights.name + ".metadata")
        if metadata.is_file():
            lines = metadata.read_text().splitlines()
            record.update(download_revision=lines[0], download_etag=lines[1])
        files[weights.name] = record
    return files


def main() -> None:
    a = arguments()
    os.umask(0o077)
    root = a.output_root/a.run_id
    if a.stage == "report":
        report(root)
        print(root/"REPORT.md")
        return
    db = a.reasoning_bank/"third_party/webarena/test.raw.json"
    eligible, selected = select_tasks(read(db),a.tasks)
    tasks = {"shopping_ids":[t["task_id"] for t in eligible],"count":len(eligible),
             "selected":[{k:t[k] for k in ("task_id","intent_template_id","intent")} for t in selected],
             "rotation":[list(ARMS[i%3:]+ARMS[:i%3]) for i in range(len(selected))]}
    if a.dry_run:
        print(json.dumps(tasks,indent=2))
        return
    root.mkdir(parents=True,exist_ok=True)
    with ExitStack() as ctx:
        ctx.enter_context(deadline(a.job_timeout))
        lock = ctx.enter_context((root/".lock").open("a"))
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        preflight = {"time": now(), "selection": tasks, "reasoning_bank": gitrev(a.reasoning_bank)}
        try:
            model = Model(a.memt_url, a.checkpoint, a.state_dir, a.request_timeout)
        except Exception as exc:
            write(root/"preflight.json", dict(preflight, blockers=[f"MemT: {exc}"]))
            raise
        if a.stage == "native-probe":
            stage(root/"native-probe",{"checkpoint":model.identity,"role":"unscored diagnostic"},a.resume,
                  lambda out:probe(model,out,a))
            return
        overlay = Path(ctx.enter_context(tempfile.TemporaryDirectory(prefix="shopping-harness-")))
        try:
            integration = harness.runtime(a.reasoning_bank, overlay, a.shopping_url or "http://shopping.invalid")
        except Exception as exc:
            write(root/"preflight.json", dict(preflight, memt=model.caps, blockers=[f"Browser harness: {exc}"]))
            raise
        site = None
        blockers = []
        try:
            site = Store(a.shopping_url,a.qmp,a.baseline)
            if a.stage == "prepare-reset":
                exclusive = ctx.enter_context((a.qmp.parent/"experiment.lock").open("a"))
                fcntl.flock(exclusive,fcntl.LOCK_EX|fcntl.LOCK_NB)
                site.prepare()
            if a.stage in ("extract", "encode"):
                baseline = read(a.baseline)
            else:
                baseline = site.check()
        except Exception as exc:
            baseline = None
            blockers.append(str(exc))
        info = {"time":now(),"memt":model.caps,"server":model.server,"context":model.context,
                "evaluator_path":integration.evaluator,"evaluator_sha256":integration.evaluator_sha256,
                "fuzzy_evaluator":"gemini-2.5-pro disabled; unavailable when invoked",
                "site":a.shopping_url,"baseline":baseline,"blockers":blockers,"architecture":platform.machine(),
                "disk_free_bytes":shutil.disk_usage(root).free,
                "gpu":subprocess.run(["nvidia-smi","--query-gpu=name,memory.total","--format=csv,noheader"],
                                     capture_output=True,text=True,timeout=10).stdout.strip() if shutil.which("nvidia-smi") else None,
                "seed_forwarded":True,"per_request_seed_used_by_sampler":model.server["enable_deterministic_inference"]}
        write(root/"preflight.json",info)
        if a.stage in ("preflight","prepare-reset"):
            write(root/"selection.json",tasks)
            print(json.dumps(info,indent=2))
            if blockers:
                raise SystemExit(2)
            return
        settings = {k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()
                    if k not in ("stage","resume","dry_run","conditions","output_root","tasks")}
        deps = {k:importlib.metadata.version(k) for k in ("browsergym-core","browsergym-webarena","playwright","transformers")}
        manifest = {"protocol":"same-task retry adaptation v1","settings":settings,"selection":tasks,
                    "code":{p.name:digest(p) for p in Path(__file__).parent.glob("*.py")},
                    "jiuwenswarm":gitrev(REPO),"memt":gitrev(REPO/"memt-1.0"),"reasoning_bank":PIN,
                    "dataset_sha256":digest(db),"dependencies":deps,"checkpoint_identity":model.identity,
                    "checkpoint_weights":checkpoint_receipts(a.checkpoint),
                    "server":model.server,"prefill":model.prefill,"baseline_id":baseline["baseline_id"] if baseline else None}
        if blockers:
            if not (root/"manifest.json").exists():
                write(root/"tasks.json",tasks)
                report(root)
            raise RuntimeError("; ".join(blockers))
        if (root/"manifest.json").exists():
            if read(root/"manifest.json") != manifest:
                raise ValueError("Frozen run configuration or software changed; use a new run ID")
        else:
            write(root/"manifest.json",manifest)
        write(root/"tasks.json",tasks)
        exclusive = ctx.enter_context((a.qmp.parent/"experiment.lock").open("a"))
        fcntl.flock(exclusive,fcntl.LOCK_EX|fcntl.LOCK_NB)
        failures = []
        for i,t in enumerate(selected):
            try:
                run_task(root,manifest,t,i,a,model,site,integration)
            except Exception as exc:
                failures.append({"task":t["task_id"],"error":str(exc),"type":type(exc).__name__})
                write(root/"failures.json",failures)
                if isinstance(exc,TimeoutError):
                    break
        report(root)
        if failures:
            raise RuntimeError(str(failures))


if __name__ == "__main__":
    main()
