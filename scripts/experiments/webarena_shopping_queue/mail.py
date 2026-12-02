"""Receipt-backed, deduplicated Gmail notifications for this authorized run."""
import hashlib
import importlib.util
import signal
from pathlib import Path

from scripts.experiments.webarena_shopping_rsi.artifacts import now, read, write


def deliver(root: Path, key: str, title: str, body: str, recipient: str, mime_type: str = "text/plain") -> None:
    folder = root / "mail"
    receipt = folder / f"{key}.json"
    if receipt.is_file():
        return
    folder.mkdir(exist_ok=True)
    tag = "WA" + hashlib.sha256(f"{root.resolve()}:{key}".encode()).hexdigest()[:18]
    subject = f"WebArena Shopping | {title} [{tag}]"
    suffix = "html" if mime_type == "text/html" else "txt"
    body_file = folder / f"{key}.{suffix}"
    if not body_file.exists():
        body_file.write_text(body, encoding="utf-8")
    transport = Path.home() / "Documents/LongMemEval/gmail_job.py"
    spec = importlib.util.spec_from_file_location("local_gmail_transport", transport)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with module.Gmail() as gmail:
        def search():
            result = gmail.call("gmail.search_email_ids", {
                "query": f"in:sent to:{recipient} subject:{tag}", "max_results": 5})
            return result["structuredContent"]["message_ids"]
        ids = search()
        if not ids:
            result = gmail.call("gmail.send_email", {
                "to": recipient, "subject": subject,
                "payload": {"mime_type": mime_type, "body": {"content": body_file.read_text()}},
                "response_fields": ["id", "thread_id"]})
            data = result.get("structuredContent") or {}
            msg = data.get("id") or data.get("message", {}).get("id")
            ids = [msg] if msg else search()
        if not ids:
            raise RuntimeError("Gmail delivery is unconfirmed")
        write(receipt, {"message_id": ids[0], "subject": subject, "to": recipient, "sent": now()})


def enqueue(root: Path, key: str, title: str, body: str, recipient: str, mime_type: str = "text/plain") -> None:
    path = root / "outbox" / (key + ".json")
    if not path.exists():
        write(path, dict(key=key, title=title, body=body, recipient=recipient, mime_type=mime_type))


def flush(root: Path) -> None:
    def expired(*_):
        raise TimeoutError("Gmail connector timed out")
    previous = signal.signal(signal.SIGALRM, expired)
    try:
        for path in sorted((root / "outbox").glob("*.json")):
            event = read(path)
            try:
                signal.alarm(90)
                deliver(root, **event)
            except Exception as exc:
                write(root / "mail-errors" / path.name, {"time": now(), "error": str(exc)})
                print(f"Pending email {path.stem}: {type(exc).__name__}", flush=True)
                break
            finally:
                signal.alarm(0)
    finally:
        signal.signal(signal.SIGALRM, previous)
