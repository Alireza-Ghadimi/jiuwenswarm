"""Private, content-addressed stage receipts and deterministic task selection."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ARMS = ("no_lessons", "text_lessons", "tensor_lessons")
SOURCE = "source_no_lessons"
PIN = "ed80611788292ea739f1effd31f16c53823b8a0d"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temp, path)


def append(path: Path, value: object) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + "\n")


def records(path: Path) -> list:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def verify(folder: Path, key: str | None = None, *, file_digest=digest) -> dict:
    receipt = read(folder / "complete.json")
    if key is not None and key != receipt["input_hash"]:
        raise ValueError(f"Input identity changed: {folder}")
    if not receipt["outputs"] or any(file_digest(folder / name) != sha for name, sha in receipt["outputs"].items()):
        raise ValueError(f"Output hash mismatch: {folder}")
    return receipt


def stage(folder: Path, inputs: dict, resume: bool, operation) -> dict:
    key = identity(inputs)
    if folder.exists():
        if resume and (folder / "complete.json").is_file():
            return verify(folder, key)
        raise ValueError(f"Partial or existing stage requires inspection: {folder}")
    folder.mkdir(parents=True)
    write(folder / "started.json", {"time": now(), "inputs": inputs, "input_hash": key})
    try:
        operation(folder)
        hashes = {str(p.relative_to(folder)): digest(p) for p in folder.rglob("*") if p.is_file()}
        receipt = {"input_hash": key, "outputs": hashes, "finished": now()}
        write(folder / "complete.json", receipt)
        return receipt
    except Exception as exc:
        write(folder / "failure.json", {"type": type(exc).__name__, "message": str(exc), "time": now(),
                                       "uncertain": getattr(exc, "uncertain", False),
                                       "transaction": getattr(exc, "transaction", None)})
        raise


def select_tasks(catalog: list, explicit: list[int] | None) -> tuple[list, list]:
    eligible = sorted((t for t in catalog if t["sites"] == ["shopping"]), key=lambda t: t["task_id"])
    by_id = {t["task_id"]: t for t in eligible}
    if explicit:
        if len(set(explicit)) != len(explicit) or not set(explicit) <= by_id.keys():
            raise ValueError("Duplicate or non-Shopping task ID")
        selected = [by_id[i] for i in explicit]
    else:
        unique = {}
        for task in eligible:
            unique.setdefault(task["intent_template_id"], task)
        selected = list(unique.values())[:3]
        selected += [t for t in eligible if t not in selected][:3-len(selected)]
    if not selected:
        raise ValueError("No Shopping tasks")
    return eligible, selected


def system_text(base: str, arm: str, payload: str | None) -> str:
    if arm not in (*ARMS, SOURCE, "experience_tensor"):
        raise ValueError("Unknown arm")
    system = base + "\nApply relevant available guidance."
    if arm == "text_lessons":
        if not payload:
            raise ValueError("Missing text lessons")
        return system + "\n\n" + payload
    return system


def canonical(items: list) -> str:
    fields = ("title", "description", "content")
    if not isinstance(items, list) or not 1 <= len(items) <= 3:
        raise ValueError("Expected one to three lessons")
    for item in items:
        if not isinstance(item, dict) or set(item) != set(fields):
            raise ValueError("Invalid lesson fields")
        if not all(isinstance(item[k], str) and item[k].strip() for k in fields):
            raise ValueError("Empty lesson field")
    return "\n\n".join("\n".join(f"{k.title()}: {item[k]}" for k in fields) for item in items) + "\n"
