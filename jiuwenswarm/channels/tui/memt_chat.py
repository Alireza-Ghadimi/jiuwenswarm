"""Run one text turn against the GB10 launcher's local native MemT server."""

import fcntl
import hashlib
import json
import os
import re
import sys
from pathlib import Path


def snapshot_path(session_id: str) -> Path:
    """Map each JiuwenSwarm session to one server-side safetensors file."""
    if re.fullmatch(r"[A-Za-z0-9_.-]{1,115}", session_id):
        stem = f"tui-{session_id}"
    else:
        stem = "tuihash-" + hashlib.sha256(session_id.encode()).hexdigest()
    return Path(os.environ["MEMT_RUNTIME_DIR"]).resolve() / "state" / f"{stem}.safetensors"


def memory_path(session_id: str, name: str | None) -> Path:
    if name is None:
        return snapshot_path(session_id)
    # Long session IDs already use a hashed filename. The list exposes that file
    # with a selectable handle when its original session name is unavailable.
    if re.fullmatch(r"#[0-9a-f]{64}", name):
        return snapshot_path(session_id).parent / f"tuihash-{name[1:]}.safetensors"
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", name):
        raise ValueError("Invalid memory name. Choose a name from /memt list.")
    return snapshot_path(name)


def saved_memory_names(directory: Path) -> list[str]:
    names = []
    for path in directory.glob("tui*.safetensors"):
        if path.is_symlink() or not path.is_file():
            continue
        match = re.fullmatch(r"tui-([A-Za-z0-9_.-]{1,115})|tuihash-([0-9a-f]{64})", path.stem)
        if match:
            names.append(match[1] or f"#{match[2]}")
    return sorted(names)


def run_turn(path: Path, prompt: str, *, require_existing: bool = False) -> dict:
    from memt_sglang.client import MemTSession, NativeClient, load_chat_format
    from transformers import AutoTokenizer

    checkpoint = os.environ["MEMT_CHECKPOINT"]
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    chat_format, parser = load_chat_format(
        checkpoint, tokenizer=tokenizer, chat_template_kwargs={"enable_thinking": False},
    )
    client = NativeClient("http://127.0.0.1:30000")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        restored = path.is_file()
        if require_existing and not restored:
            raise FileNotFoundError(f"Selected memory {path.name} is missing. Choose a memory with /memt use.")
        with MemTSession(client, chat_format, parser, state=path.name if restored else None) as session:
            result = session.chat(prompt, enable_memory=True, enable_thinking=False, return_dict=True)
            reply = {"answer": result["answer"], "restored": restored, "path": str(path)}
            if not result["turn_completed"] or not result["memory_updated"]:
                return {**reply, "saved": False, "warning": f"Incomplete turn ({result['finish_reason']}). No snapshot written."}
            try:
                receipt = session.save_state(path.name, overwrite=restored)
                if receipt["path"] != path.name or receipt["publication"] != "published" or not path.is_file():
                    raise RuntimeError(f"Check the server state directory for {path}.")
            except Exception as exc:
                return {**reply, "saved": False, "warning": f"Snapshot save unconfirmed. {exc}"}
            return {**reply, "saved": True}


def main() -> None:
    request = json.load(sys.stdin)
    name = request.get("memory")
    path = memory_path(request["session"], name)
    if request["action"] == "status":
        result = {
            "path": str(path),
            "exists": path.is_file() and not path.is_symlink(),
            "memories": saved_memory_names(path.parent),
        }
    elif request["action"] == "chat":
        result = run_turn(path, request["prompt"], require_existing=name is not None)
    else:
        raise ValueError("Unknown MemT action")
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(str(exc))
