"""Run a single source pipeline or retry in a private browser, VM and MemT session."""
import argparse
import fcntl
import json
import os
import re
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from ..webarena_shopping_queue.worker import setup_timeout
from ..webarena_shopping_rsi import harness, lessons
from ..webarena_shopping_rsi.__main__ import deadline
from ..webarena_shopping_rsi.artifacts import ARMS, SOURCE, canonical, digest, identity, now, read, stage, verify, write
from ..webarena_shopping_rsi.native import Model
from ..webarena_shopping_rsi.repeatability import BrowserControl
from ..webarena_shopping_rsi.reset import Store
from .extractor_model import ChatGPTExtractorModel
from .proxy import storefront_proxy


def decode_lessons(raw):
    """Accept lossless JSON wrappers. The existing canonical validator checks every field."""
    raw = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*\n(.*)\n```",raw,re.DOTALL | re.IGNORECASE)
    value = json.loads(fence[1] if fence else raw)
    if isinstance(value,dict) and set(value)=={"response","error"} and not value["error"]:
        value=value["response"]
    if isinstance(value,str):
        value=json.loads(value)
    if isinstance(value,dict) and set(value)=={"lessons"}:
        value=value["lessons"]
    if isinstance(value,dict) and set(value)=={"title","description","content"}:
        value=[value]
    if isinstance(value,list):
        value=[json.loads(item) if isinstance(item,str) else item for item in value]
    return value


class SynchronizedBrowser(BrowserControl):
    def __init__(self, out, reference, port, group, role):
        super().__init__(out, reference)
        self.port = port
        self.group = group
        self.role = role

    def observe(self, env, agent):
        if self.index == 0:
            proof = env.page.evaluate("""async () => {
                const r=await fetch('/customer/section/load/?sections=customer',{cache:'no-store'});
                return {replica:r.headers.get('X-Experiment-Replica'),authenticated:!!(await r.json()).customer?.firstname};
            }""")
            if proof != {"replica":str(self.port),"authenticated":True}:
                raise ValueError(f"Browser did not reach authenticated replica {self.port}")
            write(self.folder/"route.json",proof)
        return super().observe(env, agent)

    def check_start(self, tokens):
        super().check_start(tokens)
        if self.group is None:
            return
        write(self.group/f"{self.role}.ready.json",{"at":now(),"pid":os.getpid()})
        end=time.monotonic()+600
        while not all((self.group/f"{arm}.ready.json").exists() for arm in ARMS):
            if (self.group/"release-partial").exists():
                return
            if time.monotonic()>end:
                raise TimeoutError("Timed out waiting for all three retry sessions")
            time.sleep(.05)
        # All sessions are live, initialized, and ready for the first native generation.


def task_run(root: Path, tid: int, repeat: int, role: str, lane: int, group: Path | None):
    manifest=read(root/"manifest.json")
    if tid not in manifest["tasks"] or not 1 <= repeat <= manifest["chains_per_task"]:
        raise ValueError("Task or repeat outside the run manifest")
    full=read(root.parent/"full-01/manifest.json")
    args=SimpleNamespace(**full["settings"])
    rb=Path(args.reasoning_bank)
    task=next(t for t in read(rb/"third_party/webarena/test.raw.json") if t["task_id"]==tid and t["sites"]==["shopping"])
    case=root/f"task-{tid}"/f"chain-{repeat:02}"
    source=case/SOURCE
    port=17873+lane
    guest=root/"guests"/str(lane)
    shared={"protocol":identity(manifest),"task_id":tid,"config":identity(task),"chain":repeat}
    with (guest/"experiment.lock").open("a") as lock, tempfile.TemporaryDirectory() as tmp, storefront_proxy(args.shopping_url,port) as proxy:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        integration=harness.runtime(rb,Path(tmp),args.shopping_url)
        setup_timeout(integration)
        env_type=integration.env
        def environment(*positional, **kwargs):
            return env_type(*positional,**kwargs,pw_chromium_kwargs={"proxy":proxy},pw_context_kwargs={"proxy":proxy})
        integration.env=environment
        model=Model(args.memt_url,Path(args.checkpoint),Path(args.state_dir),args.request_timeout)
        store=Store(f"http://127.0.0.1:{port}",guest/"qmp",guest/"baseline.json")
        if model.identity!=full["checkpoint_identity"] or store.check()["baseline_id"]!=full["baseline_id"]:
            raise ValueError("Replica or model identity changed")
        def episode(out, arm, payload=None, receipt=None):
            with deadline(args.episode_timeout):
                write(out/"reset_receipt.json",dict(store.restore(),replica=lane))
                with model.reader(out,True,receipt if arm=="tensor_lessons" else None) as session:
                    write(out/"actor.json",{"session":session.id,"opened":now(),"arm":arm,"lane":lane})
                    harness.episode(integration,model,session,out,task,arm,payload if arm=="text_lessons" else None,
                                    args.source_seed if arm==SOURCE else args.retry_seed,args,
                                    expected_start=read(source/"browser_start.json") if arm!=SOURCE else None,
                                    control=SynchronizedBrowser(out,case.parent/"reference.json",port,group,arm))
                write(out/"closed.json",{"at":now()})
        si=dict(shared,role=SOURCE)
        if role==SOURCE:
            stage(source,si,True,lambda out:episode(out,SOURCE))
        src=verify(source,identity(si))
        ji=dict(shared,source=identity(src))
        if manifest.get("save_raw_experience"):
            def archive_raw(out):
                trajectory = source / "trajectory.jsonl"
                payload = trajectory.read_bytes().decode("utf-8")
                model.encode(payload, out, f"raw-{tid}-{repeat}", raw_experience=True)
                receipt = read(out / "encoding_receipt.json")
                if receipt["payload_sha256"] != digest(trajectory) or not receipt["tensors"]:
                    raise ValueError("Raw experience snapshot does not match the source trajectory")
            if role == SOURCE:
                stage(case / "raw_experience", ji, True, archive_raw)

        judge=case/"judge"
        extractor=case/"extractor"
        writer=case/"encoding"
        if role==SOURCE:
            stage(judge,ji,True,lambda out:lessons.judge(model,out,source,task,args.source_seed))
        # A no-lesson retry can still run independently if the lesson pipeline failed.
        if role=="no_lessons" and not (writer/"complete.json").exists():
            stage(case/role,dict(ji,arm=role),True,lambda out:episode(out,role))
            return
        ei=dict(ji,judge=identity(verify(judge,identity(ji))))
        if role==SOURCE:
            def extract(out):
                name = manifest.get("extractor_model")
                provider = ChatGPTExtractorModel(name) if name else model
                lessons.extract(provider, out, judge, task, args.source_seed, decode_lessons)
            stage(extractor, ei, True, extract)
        wi=dict(shared,lessons=identity(verify(extractor,identity(ei))))
        payload=(extractor/"lessons.txt").read_bytes().decode()
        if canonical(read(extractor/"lessons.json")["items"])!=payload:
            raise ValueError("Frozen canonical content mismatch")
        if role==SOURCE:
            stage(writer,wi,True,lambda out:model.encode(payload,out,f"{tid}-{repeat}"))
            return
        enc=verify(writer,identity(wi))
        receipt=read(writer/"encoding_receipt.json")
        if receipt["payload_sha256"]!=digest(extractor/"lessons.txt"):
            raise ValueError("Tensor and text payload hashes differ")
        stage(case/role,dict(wi,encoding=identity(enc),arm=role),True,
              lambda out:episode(out,role,payload,receipt))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("task",type=int)
    p.add_argument("repeat",type=int)
    p.add_argument("role",choices=(SOURCE,*ARMS))
    p.add_argument("lane",type=int,choices=range(3))
    p.add_argument("--group",type=Path)
    a=p.parse_args()
    os.umask(0o077)
    task_run(a.root.resolve(),a.task,a.repeat,a.role,a.lane,a.group)
