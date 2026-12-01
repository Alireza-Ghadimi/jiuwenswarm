"""Execute one benchmark case serially, retaining each stage and any failed attempts."""
import fcntl
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from scripts.experiments.webarena_shopping_rsi import harness
from scripts.experiments.webarena_shopping_rsi.__main__ import deadline, run_task
from scripts.experiments.webarena_shopping_rsi.artifacts import ARMS, append, now, read, write
from scripts.experiments.webarena_shopping_rsi.native import Model
from scripts.experiments.webarena_shopping_rsi.reset import Store
from .run import inspect_task, recover, stages


# Cold Magento catalog images are generated inside the emulated guest. Allow the
# upstream task setup to finish loading them before the five actor steps begin.
SETUP_NAVIGATION_MS = 420_000


def setup_timeout(runtime):
    parent = runtime.task
    class ShoppingTask(parent):
        def setup(self, page):
            page.set_default_navigation_timeout(SETUP_NAVIGATION_MS)
            try:
                return super().setup(page)
            finally:
                page.set_default_navigation_timeout(90_000)
    runtime.task = ShoppingTask


def work(root: Path, tid: int):
    manifest = read(root/"manifest.json")
    settings = manifest["settings"]
    a = SimpleNamespace(**settings, resume=True)
    index = next(i for i,t in enumerate(manifest["selection"]["selected"]) if t["task_id"]==tid)
    rb=Path(a.reasoning_bank)
    task=next(t for t in read(rb/"third_party/webarena/test.raw.json") if t["task_id"]==tid)
    start=time.monotonic()
    source,judge,extractor,writer,*retries=stages(root,tid)
    stages_by_arm=dict(zip(ARMS,retries,strict=True))
    failures=[]
    event=root/"events"/f"{tid}.jsonl"
    event.parent.mkdir(exist_ok=True)
    with (Path(a.qmp).parent/"experiment.lock").open("a") as lock, tempfile.TemporaryDirectory() as temp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        model=Model(a.memt_url,Path(a.checkpoint),Path(a.state_dir),a.request_timeout)
        if model.identity!=manifest["checkpoint_identity"] or model.server!=manifest["server"]:
            raise ValueError("The serving model or effective settings changed")
        runtime=harness.runtime(rb,Path(temp),a.shopping_url)
        setup_timeout(runtime)
        append(event,{"at":now(),"setup_navigation_ms":SETUP_NAVIGATION_MS,"actor_timeout_ms":90000})
        site=Store(a.shopping_url,Path(a.qmp),Path(a.baseline))
        if site.check()["baseline_id"] != manifest["baseline_id"]:
            raise ValueError("The baseline identity changed")
        def run(stage, folders, arm=None):
            a.stage=stage
            a.conditions=[arm] if arm else list(ARMS)
            for attempt in range(3):
                if attempt:
                    time.sleep(12)
                for folder in folders:
                    if folder.exists() and not (folder/"complete.json").exists():
                        retried, detail=recover(folder,root)
                        append(event,{"at":now(),"stage":stage,"arm":arm,"recovered":retried,"detail":detail})
                        if not retried:
                            f=read(folder/"failure.json") if (folder/"failure.json").exists() else {}
                            failures.append({"stage":stage,"arm":arm,"error":f.get("message",detail),
                                             "debug":detail,"attempts":attempt+1})
                            return False
                try:
                    with deadline(a.job_timeout):
                        run_task(root,manifest,task,index,a,model,site,runtime)
                    return True
                except Exception as exc:
                    error=f"{type(exc).__name__}: {exc}"
                    append(event,{"at":now(),"stage":stage,"arm":arm,"attempt":attempt+1,"error":error})
                    if attempt==2 or not any(f.exists() and not (f/"complete.json").exists() for f in folders):
                        failures.append({"stage":stage,"arm":arm,"error":error,"attempts":attempt+1,
                                         "debug":"Inspected stage receipts. Further automatic replay is unsafe or exhausted."})
                        return False
        if run("collect",[source]) and run("extract",[judge,extractor]) and run("encode",[writer]):
            for arm in manifest["selection"]["rotation"][index]:
                run("retry",[stages_by_arm[arm]],arm)
    evidence={} if failures else inspect_task(root,tid)
    write(root/"cases"/f"{tid}.json",{"task":tid,"status":"blocked" if failures else "complete",
          "seconds":time.monotonic()-start,"finished":now(),"failures":failures,"evidence":evidence})
