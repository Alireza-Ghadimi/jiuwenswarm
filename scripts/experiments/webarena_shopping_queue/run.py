"""Gate the full run on authenticated, scored-or-explicitly-unavailable smoke episodes."""
import hashlib
import os
import time
from pathlib import Path

from scripts.experiments.webarena_shopping_rsi.artifacts import (
    ARMS, canonical, digest, identity, now, read, records, select_tasks, verify, write,
)


def stages(root, tid):
    tid = str(tid)
    return [root/"source"/tid, root/"lessons"/tid/"judge", root/"lessons"/tid/"extractor",
            root/"snapshots"/tid, *(root/"retries"/tid/arm/"1" for arm in ARMS)]


def inspect_task(root: Path, tid: int) -> dict:
    source, judge, extractor, writer, *retries = stages(root, tid)
    receipts = {str(p.relative_to(root)): verify(p) for p in [source, judge, extractor, writer,*retries]}
    provenance = source.resolve().parents[1]
    manifest = read(provenance/"manifest.json")
    db = Path(manifest["settings"]["reasoning_bank"])/"third_party/webarena/test.raw.json"
    catalog = read(db)
    config = next(t for t in catalog if t["task_id"] == tid and t["sites"] == ["shopping"])
    common = {"manifest":identity(manifest),"task":str(tid),"config_hash":identity(config)}
    def receipt(folder, inputs):
        item=receipts[str(folder.relative_to(root))]
        if item["input_hash"]!=identity(inputs):
            raise ValueError(f"Stage input provenance mismatch: {folder}")
        return identity(item)
    src_hash = receipt(source,dict(common,role="source_no_lessons"))
    judge_inputs = dict(common,source=src_hash)
    jud_hash = receipt(judge,judge_inputs)
    ext_hash = receipt(extractor,dict(judge_inputs,judge=jud_hash))
    encoding_inputs = dict(common,lessons=ext_hash)
    snapshot_hash = receipt(writer,encoding_inputs)
    for arm, folder in zip(ARMS,retries,strict=True):
        receipt(folder,dict(encoding_inputs,snapshot=snapshot_hash,arm=arm))
    bundle = (extractor/"lessons.txt").read_bytes()
    enc = read(writer/"encoding_receipt.json")
    if (canonical(read(extractor/"lessons.json")["items"]).encode() != bundle
            or hashlib.sha256(bundle).hexdigest() != enc["payload_sha256"] or not enc["restored"]
            or digest(writer/"lesson.safetensors") != enc["sha256"]):
        raise ValueError(f"Lesson identity or independent restore failed for {tid}")
    state = read(source/"reset_receipt.json")
    original = read(source/"browser_start.json")
    rewards = {}
    session_ids = [enc["writer"], enc["verifier"]]
    for role in (judge, extractor):
        audit = read(role/"memory_audit.json")
        if audit["memory_read"] or audit["has_memory"] or not audit["unchanged_flags"]:
            raise ValueError("Proxy model session policy mismatch")
        session_ids.append(audit["session"])
    for condition, folder in zip(("source_no_lessons", *ARMS), [source,*retries], strict=True):
        result = read(folder/"result.json")
        audit = read(folder/"memory_audit.json")
        session_ids.append(audit["session"])
        reset = read(folder/"reset_receipt.json")
        start = read(folder/"browser_start.json")
        score = read(folder/"official_evaluation.json")
        calls = records(folder/"requests.jsonl")
        if (not calls or not audit["memory_read"] or not audit["unchanged_flags"]
                or any(reset[k] != state[k] for k in ("baseline_id","state_sha256","account_id"))
                or any(start[k] != original[k] for k in ("url","title","account_name_hash"))):
            raise ValueError(f"Session, reset or browser start differed for {tid} {condition}")
        if condition == "tensor_lessons":
            if not (audit["has_memory"] and audit["master_unchanged"] and audit["published_tensor_unchanged"]):
                raise ValueError("Tensor audit failed")
        elif audit["has_memory"] or not audit["empty_export"]:
            raise ValueError("Expected an empty native state")
        for call in calls:
            text = call["messages"][0]["content"].encode()
            if (condition=="text_lessons" and not text.endswith(b"\n\n"+bundle)
                    or condition!="text_lessons" and bundle in text):
                raise ValueError("Lesson text placement differs from protocol")
        if score["status"] not in ("evaluated","unavailable"):
            raise ValueError("Missing official evaluation attempt")
        rewards[condition] = {"reward":score["reward"], "status":score["status"],
                              "steps":result["steps"], "actions":result["browser_actions"]}
    if len(set(session_ids)) != len(session_ids):
        raise ValueError("Reused model session")
    return {"task":tid, "scores":rewards, "baseline_id":state["baseline_id"],
            "receipt_set_sha256":identity(receipts), "verified_at":now()}


def gate(smoke: Path) -> dict:
    manifest = read(smoke/"manifest.json")
    tasks = manifest["selection"]["selected"]
    if len(tasks) != 3 or not (smoke/"summary.json").is_file():
        raise ValueError("Waiting for the three-task smoke report")
    cases = [inspect_task(smoke,t["task_id"]) for t in tasks]
    for condition in ("source_no_lessons", *ARMS):
        if not any(c["scores"][condition]["actions"] for c in cases):
            raise ValueError(f"No real browser action in smoke condition {condition}")
    return {"smoke":str(smoke), "manifest_sha256":digest(smoke/"manifest.json"), "cases":cases}


def initialize(root: Path, smoke: Path, accepted: dict, db: Path) -> dict:
    original = read(smoke/"manifest.json")
    if digest(db) != original["dataset_sha256"]:
        raise ValueError("Pinned Shopping annotations changed")
    catalog,_ = select_tasks(read(db),None)
    if len(catalog) != 187:
        raise ValueError(f"Expected the pinned 187 tasks, found {len(catalog)}")
    ids = [t["task"] for t in accepted["cases"]]
    index = {x["task_id"]:x for x in catalog}
    ordered = [index[i] for i in ids] + [t for t in catalog if t["task_id"] not in ids]
    selected = [{k:t[k] for k in ("task_id","intent_template_id","intent")} for t in ordered]
    selection={"selected":selected,"shopping_ids":sorted(index),"count":len(index),
               "rotation":[list(ARMS[i%3:]+ARMS[:i%3]) for i in range(len(ordered))]}
    for filename, sha in original["code"].items():
        if digest(Path(__file__).resolve().parents[1]/"webarena_shopping_rsi"/filename) != sha:
            raise ValueError("Protocol implementation changed since smoke")
    manifest = {**original, "selection":selection, "settings":{**original["settings"],"run_id":root.name},
                "smoke_manifest_sha256":accepted["manifest_sha256"],"reused_verified_tasks":ids,
                "queue_code":{p.name:digest(p) for p in Path(__file__).parent.glob("*.py")}}
    if (root/"manifest.json").exists() and read(root/"manifest.json") != manifest:
        raise ValueError("Full run configuration or software identity changed")
    write(root/"manifest.json",manifest)
    write(root/"tasks.json",selection)
    for tid, evidence in zip(ids,accepted["cases"],strict=True):
        for phase in ("source","lessons","snapshots","retries"):
            link = root/phase/str(tid)
            target = smoke/phase/str(tid)
            link.parent.mkdir(parents=True,exist_ok=True)
            if not link.exists():
                link.symlink_to(target,target_is_directory=True)
            if link.resolve() != target.resolve():
                raise ValueError("Unexpected imported task location")
        stamp = root/"cases"/f"{tid}.json"
        if not stamp.exists():
            write(stamp,{"task":tid,"status":"complete","imported_from":str(smoke),
                         "seconds":0,"evidence":evidence,"failures":[]})
    return manifest


def recover(folder: Path, root: Path) -> tuple[bool, str]:
    if (folder/"complete.json").exists() or not folder.exists():
        return False, "No partial stage"
    if (folder/"uncertain_write.json").exists() or folder.parent.name=="snapshots":
        return False, "Possible native write or publication requires reconciliation"
    if (folder/"result.json").exists() or (folder/"parsed.json").exists():
        return False, "A result is already present; retain it for reconciliation"
    failure = read(folder/"failure.json") if (folder/"failure.json").exists() else {}
    reason = failure.get("message","worker interrupted")
    if "formatting repair" in reason:
        return False, "Model exhausted its single permitted formatting repair"
    requests_path=folder/"requests.jsonl"
    if folder.name in ("judge","extractor") and (requests_path.exists() or list(folder.glob("raw-*.txt"))):
        return False,"A proxy response or request exists; preserve the original lesson pipeline"
    infrastructure = (failure.get("type") in ("TimeoutError","ConnectionError","ReadTimeout","TargetClosedError",
                      "ConnectionResetError","HTTPError","OperationalError","FileNotFoundError")
                      or any(s in reason.lower() for s in ("connection refused","timed out","connection reset",
                                                           "target closed","socket hang up","net::err_")))
    if failure and not infrastructure:
        return False, reason
    archived=root/"interrupted"/folder.relative_to(root)
    archived.mkdir(parents=True,exist_ok=True)
    if len(list(archived.iterdir()))>=2:
        return False, "Two archived infrastructure retries already exist"
    dest=archived/str(time.time_ns())
    os.rename(folder,dest)
    return True,f"Preserved interrupted stage at {dest}. Retrying from verified inputs"


def counts(root):
    cases=[read(p) for p in sorted((root/"cases").glob("*.json"))]
    done=sum(c["status"]=="complete" for c in cases)
    blocked=len(cases)-done
    durations=[c["seconds"] for c in cases if c.get("seconds") and c["status"]=="complete"]
    if not durations and (root/"smoke-gate.json").exists():
        smoke=Path(read(root/"smoke-gate.json")["smoke"])
        for task in read(smoke/"tasks.json")["selected"]:
            source,judge,extractor,writer,*retry=stages(smoke,task["task_id"])
            elapsed=sum(read(f/"result.json")["seconds"] for f in (source,*retry))
            elapsed+=sum(r["seconds"] for f in (judge,extractor) for r in records(f/"requests.jsonl"))
            durations.append(elapsed+read(writer/"encoding_receipt.json")["seconds"])
    remaining=187-len(cases)
    estimate=(sum(durations)/len(durations)*remaining/3600) if durations else None
    return {"processed":len(cases),"complete":done,"blocked":blocked,"remaining":remaining,
            "estimated_hours_remaining":estimate,"failures":[c for c in cases if c["status"]!="complete"]}
