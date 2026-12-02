"""Recover unfinished work without changing completed stage directories."""
import json
import os
import shutil
import time
from pathlib import Path

from ..webarena_parallel_chains.worker import decode_lessons
from ..webarena_shopping_rsi import lessons
from ..webarena_shopping_rsi.artifacts import canonical, digest, now, read, records, write


def archive_partial(root: Path, folder: Path) -> Path:
    target = root/"interrupted"/folder.relative_to(root)/str(time.time_ns())
    target.parent.mkdir(parents=True, exist_ok=True)
    if not (folder/"failure.json").exists():
        write(folder/"failure.json", {"time": now(), "type": "InterruptedStage",
                                     "message": "Worker stopped before recording a completed stage"})
    folder.rename(target)
    return target


def archive_marker(case: Path) -> None:
    marker = case/"chain.json"
    if marker.exists():
        target = case/"blocker-history"/str(time.time_ns())/"chain.json"
        target.parent.mkdir(parents=True)
        marker.rename(target)


def restore_closed_episode(old: Path, out: Path) -> bool:
    """Closure is written after official evaluation and successful native context exit."""
    required = ("closed.json", "memory_audit.json", "official_evaluation.json", "result.json",
                "requests.jsonl", "trajectory.jsonl", "official_trace.jsonl", "reset_receipt.json",
                "first_input.json", "route.json", "browser_start.json", "actor.json")
    if not all((old/name).is_file() for name in required):
        return False
    audit = read(old/"memory_audit.json")
    if (not audit.get("unchanged_flags") or audit.get("pending_turns") != 0
            or not audit.get("empty_export", True) or not audit.get("master_unchanged", True)
            or not audit.get("published_tensor_unchanged", True)):
        return False
    for file in old.iterdir():
        if file.is_file() and file.name not in {"started.json","failure.json","complete.json","metrics.json",
                                                "gpt-soft.json","gpt-fuzzy.json"} and not file.name.endswith(".tmp"):
            shutil.copyfile(file, out/file.name)
    write(out/"recovery.json", {"at": now(), "closed_episode_from": str(old)})
    return True


def restore_reply(old: Path, out: Path, task: dict) -> bool:
    """Finish freezing an already accepted response after a process interruption."""
    kind = out.name
    parsed = old/"parsed.json"
    try:
        if parsed.exists():
            value = read(parsed)
        else:
            raw_files = sorted(old.glob("raw-*.txt"))
            replies = records(old/"requests.jsonl") if (old/"requests.jsonl").is_file() else []
            if raw_files:
                raw = raw_files[-1].read_text()
            elif replies and isinstance(replies[-1].get("raw_output"), str):
                raw = replies[-1]["raw_output"]
            else:
                return False
            value = decode_lessons(raw) if kind == "extractor" else json.loads(raw)
        if kind == "extractor":
            canonical(value)
        else:
            lessons.judgment(value)
            if not (old/"observable.json").is_file():
                return False
    except (ValueError, TypeError, KeyError):
        return False
    for file in old.iterdir():
        if file.is_file() and file.name not in {"failure.json", "started.json", "complete.json"} and not file.name.endswith(".tmp"):
            shutil.copyfile(file, out/file.name)
    write(out/"parsed.json", value)
    if kind == "extractor":
        lessons.freeze_items(out, task, value)
    write(out/"recovery.json", {"at": now(), "frozen_response_from": str(old)})
    return True


def refresh_native(model):
    caps = model.client.capabilities(refresh=True)
    if caps.get("snapshot_identity") != model.identity:
        raise ValueError("Native checkpoint identity changed")
    model.caps = caps


def reconcile_writer(model, previous: Path, folder: Path, document: Path, raw: bool, prefix: str) -> bool:
    """Use a confirmed export or retire a reconciled private session before another write."""
    started = read(previous/"started.json")["inputs"]
    if started["document"] != digest(document):
        raise ValueError("Interrupted writer document identity changed")
    intent_file = previous/"publication_intent.json"
    uncertain_file = previous/"uncertain_write.json"
    receipt_file = previous/"encoding_receipt.json"
    receipt = read(receipt_file) if receipt_file.is_file() else {}
    intent = read(intent_file) if intent_file.is_file() else {}
    uncertain = read(uncertain_file) if uncertain_file.is_file() else {}
    failure = read(previous/"failure.json")
    name = receipt.get("native", {}).get("path") or intent.get("snapshot") or uncertain.get("snapshot")
    session = receipt.get("writer") or intent.get("session") or uncertain.get("session")
    if name:
        if Path(name).name != name or not name.startswith(prefix):
            raise ValueError("Unexpected private writer publication")
        if intent and intent["document_sha256"] != started["document"]:
            raise ValueError("Writer intent has a different document")
        published = model.state_dir/name
        if published.exists():
            if receipt and (digest(published) != receipt["sha256"] or receipt["payload_sha256"] != started["document"]
                            or receipt["checkpoint_identity"] != model.identity):
                raise ValueError("Interrupted writer receipt failed verification")
            model.verify_publication(document.read_text(), folder, raw, name, session, 0)
            write(folder/"recovered_publication.json", {"from": str(previous), "at": now()})
            return True
        if receipt:
            archived = previous/("experience.safetensors" if raw else "lesson.safetensors")
            ensure_serving_copy(model, archived, receipt)
            model.verify_publication(document.read_text(), folder, raw, name, session, 0)
            return True
    if (uncertain or failure.get("uncertain") or failure.get("type") == "InterruptedStage") and session:
        if intent.get("epoch") == model.caps["epoch"] or not intent.get("epoch"):
            result = uncertain.get("reconciled") or model.client.recover(session)
            if result.get("status") not in ("aborted", "published", "idle", "clean"):
                raise ValueError("Previous native transaction is still unresolved")
            if uncertain.get("transaction") and result.get("transaction") != uncertain["transaction"]:
                raise ValueError("Previous native transaction identity is unresolved")
            write(folder/"retired_writer.json", {"from": str(previous), "receipt": result})
        else:
            write(folder/"retired_writer.json", {"from": str(previous), "retired_epoch": intent["epoch"],
                                                 "current_epoch": model.caps["epoch"]})
    elif not name and (failure.get("uncertain") or failure.get("type") == "InterruptedStage"):
        if not started.get("tracked_writer"):
            raise ValueError("Legacy interrupted writer has no publication identity to reconcile")
        # A tracked writer records its identity before its first write.
    return False


def ensure_serving_copy(model, archive: Path, receipt: dict) -> None:
    from tempfile import NamedTemporaryFile
    name = receipt["native"]["path"]
    if Path(name).name != name or not name.startswith("shopping-full-"):
        raise ValueError("Invalid native serving copy name")
    dest = model.state_dir/name
    if dest.exists():
        return
    if model.identity != receipt["checkpoint_identity"] or digest(archive) != receipt["sha256"]:
        raise ValueError("Frozen snapshot failed verification before restore")
    with NamedTemporaryFile(dir=model.state_dir, delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        shutil.copyfile(archive, staging)
        if digest(staging) != receipt["sha256"]:
            raise ValueError("Serving copy failed verification")
        os.replace(staging, dest)
    finally:
        staging.unlink(missing_ok=True)
