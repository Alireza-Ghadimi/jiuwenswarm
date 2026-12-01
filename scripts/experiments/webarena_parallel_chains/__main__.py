"""Run ten chains per task, synchronize the three retry workers, and report paired results."""
import argparse
import fcntl
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from statistics import mean

from ..webarena_shopping_rsi.artifacts import ARMS, SOURCE, digest, now, read, records, write
from . import extractor_model, worker

TASKS=(24,274)
ROLES=(SOURCE,*ARMS)


def intervals_overlap(series):
    """Maximum simultaneous native requests and seconds with all three in flight."""
    events=[]
    for calls in series:
        for c in calls:
            if "seconds" in c and "rid" in c:
                start=datetime.fromisoformat(c["time"]).timestamp()
                events.extend([(start,1),(start+c["seconds"],-1)])
    active=peak=0
    triple=0
    prev=0
    for t,d in sorted(events):
        if active==3:
            triple+=t-prev
        active+=d
        peak=max(peak,active)
        prev=t
    return peak,triple


def report(root):
    manifest = read(root / "manifest.json")
    results=[]
    for tid in manifest["tasks"]:
        for repeat in range(1, manifest["chains_per_task"] + 1):
            case=root/f"task-{tid}"/f"chain-{repeat:02}"
            row={"task":tid,"chain":repeat,"scores":{}}
            calls=[]
            for role in ROLES:
                folder=case/role
                if not (folder/"complete.json").exists():
                    continue
                score=read(folder/"official_evaluation.json")
                if score["status"]=="evaluated":
                    row["scores"][role]=score["reward"]
                if role!=SOURCE:
                    calls.append(records(folder/"requests.jsonl"))
            row["peak_requests"],row["three_inflight_seconds"]=intervals_overlap(calls)
            results.append(row)
    table={}
    def fields(rows):
        out={}
        for role in ROLES:
            values=[r["scores"][role] for r in rows if role in r["scores"]]
            out[role]={"n":len(values),"average":mean(values) if values else None}
        pairs=[r["scores"] for r in rows if SOURCE in r["scores"] and ARMS[0] in r["scores"]]
        source_only=sum(p[SOURCE]>p[ARMS[0]] for p in pairs)
        retry_only=sum(p[SOURCE]<p[ARMS[0]] for p in pairs)
        out["agreement"]={"n":len(pairs),"agree":len(pairs)-source_only-retry_only,"source_only":source_only,"retry_only":retry_only}
        out["delta"]={}
        for a,b in (("no_lessons",SOURCE),("text_lessons","no_lessons"),("tensor_lessons","no_lessons"),("tensor_lessons","text_lessons")):
            diff=[r["scores"][a]-r["scores"][b] for r in rows if a in r["scores"] and b in r["scores"]]
            out["delta"][a+" - "+b]={"n":len(diff),"mean":mean(diff) if diff else None}
        return out
    for t in manifest["tasks"]:
        table[str(t)]=fields([r for r in results if r["task"]==t])
    table["combined"]=fields(results)
    write(root/"summary.json",{"at":now(),"chains":results,"table":table})
    lines=["# WebArena parallel retry chains","","Official mean rewards. Each cell includes its valid episode count.",
           "","|Task|Source|No lessons|Text lessons|Tensor lessons|Source/retry agreement|",
           "|---|---:|---:|---:|---:|---:|"]
    for key,data in table.items():
        cells=[f"{data[k]['average']:.2f} ({data[k]['n']})" if data[k]["n"] else "—" for k in ROLES]
        a=data["agreement"]
        lines.append("|"+"|".join([key,*cells,f"{a['agree']}/{a['n']}"])+"|")
    if manifest.get("extractor_model"):
        lines.extend(["", "Primary paired comparison, tensor minus text.", "",
                      "| Task | Scored pairs | Mean difference |", "|---|---:|---:|"])
        for task in manifest["tasks"]:
            pair = table[str(task)]["delta"]["tensor_lessons - text_lessons"]
            effect = f"{pair['mean']:+.2f}" if pair["n"] else "—"
            lines.append(f"| {task} | {pair['n']} | {effect} |")
    lines.extend(["","|Task|Chain|Source|No lessons|Text lessons|Tensor lessons|Peak simultaneous requests|",
                  "|---|---:|---:|---:|---:|---:|---:|"])
    for row in results:
        lines.append("|"+"|".join([str(row["task"]),str(row["chain"]),*[str(row["scores"].get(k,"—")) for k in ROLES],str(row["peak_requests"])])+"|")
    (root/"REPORT.md").write_text("\n".join(lines)+"\n")


def launch(root,case,task,repeat,role,lane,group=None):
    log=case/(role+".log")
    cmd=[sys.executable,"-u","-m","scripts.experiments.webarena_parallel_chains.worker",
         str(root),str(task),str(repeat),role,str(lane)]
    if group:
        cmd.extend(["--group",str(group)])
    with log.open("a") as stream:
        return subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT)


def main(root, tasks=TASKS, chains=10, gpt_model=None):
    isolation=read(root/"isolation.json")
    if isolation["canary_visible"]!=[True,False,False] or not isolation["restored_after"]:
        raise ValueError("Unverified storefront isolation")
    full=read(root.parent/"full-01/manifest.json")
    paths=[Path(worker.__file__),Path(__file__).with_name("proxy.py"),
           Path(worker.harness.__file__),Path(worker.lessons.__file__)]
    catalog = read(Path(full["settings"]["reasoning_bank"]) / "third_party/webarena/test.raw.json")
    eligible = {t["task_id"] for t in catalog if t["sites"] == ["shopping"]}
    if not tasks or len(set(tasks)) != len(tasks) or not set(tasks) <= eligible or chains < 1:
        raise ValueError("Expected distinct Shopping tasks and a positive repeat count")
    if gpt_model:
        paths.extend([Path(extractor_model.__file__), Path(sys.modules[worker.Model.__module__].__file__)])
    manifest={"tasks":list(tasks),"chains_per_task":chains,"retries":list(ARMS),"source_seed":41,"retry_seed":42,
              "temperature":full["settings"]["temperature"],"steps":full["settings"]["steps"],
              "actor_tokens":full["settings"]["actor_tokens"],"original_manifest":digest(root.parent/"full-01/manifest.json"),
              "isolation":digest(root/"isolation.json"),"protocol_code":{p.name:digest(p) for p in paths},
              "parallelism":3,"first_query_barrier":True,"ordering":"alternate tasks; rotate treatments across replicas",
              "normalization":"identical initial model tokens with only the text lesson payload removed"}
    if gpt_model:
        manifest.update(extractor_model=gpt_model, save_raw_experience=True,
                        raw_payload="exact UTF-8 source trajectory.jsonl", primary_pair="tensor_lessons - text_lessons")
    if (root/"manifest.json").is_file() and read(root/"manifest.json")!=manifest:
        raise ValueError("Frozen run configuration changed")
    write(root/"manifest.json",manifest)
    with (root/"controller.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for repeat in range(1, manifest["chains_per_task"] + 1):
            for t in manifest["tasks"]:
                case=root/f"task-{t}"/f"chain-{repeat:02}"
                case.mkdir(parents=True,exist_ok=True)
                if (case/"chain.json").exists():
                    continue
                write(root/"progress.json",{"at":now(),"task":t,"chain":repeat,"phase":"source, judge, extraction, encoding"})
                code=launch(root,case,t,repeat,SOURCE,(repeat-1)%3).wait()
                if code and not (case/SOURCE/"complete.json").exists():
                    write(case/"chain.json",{"source_exit":code,"retry_exits":{},"at":now()})
                    report(root)
                    continue
                arms=ARMS if not code else ("no_lessons",)
                group=case/("group-"+uuid.uuid4().hex[:12])
                group.mkdir()
                write(root/"progress.json",{"at":now(),"task":t,"chain":repeat,"phase":"parallel retries"})
                jobs={arm:launch(root,case,t,repeat,arm,(i+repeat-1)%3,group if len(arms)==3 else None) for i,arm in enumerate(arms)}
                while any(proc.poll() is None for proc in jobs.values()):
                    if any(proc.returncode is not None and not (group/f"{arm}.ready.json").exists() for arm,proc in jobs.items()):
                        (group/"release-partial").touch()
                    time.sleep(.5)
                write(case/"chain.json",{"source_exit":code,"retry_exits":{a:p.returncode for a,p in jobs.items()},"at":now()})
                report(root)
        write(root/"finished.json",{"at":now(),"report_sha256":digest(root/"REPORT.md")})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--tasks", nargs="+", type=int, default=TASKS)
    p.add_argument("--chains", type=int, default=10)
    p.add_argument("--extractor-model", help="ChatGPT Codex model for extraction; also archive the raw source tensor")
    args=p.parse_args()
    os.umask(0o077)
    main(args.root.resolve(), args.tasks, args.chains, args.extractor_model)
