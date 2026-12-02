"""MemT stateless queries against an immutable, session-local published state."""
import hashlib
import os
import shutil
import struct
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .artifacts import append, digest, now, write


def payload_hash(path: Path) -> str:
    """Ignore safetensors JSON key ordering when comparing two native exports."""
    with path.open("rb") as stream:
        size = struct.unpack("<Q", stream.read(8))[0]
        stream.seek(8 + size)
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Model:
    def __init__(self, endpoint: str, checkpoint: Path, state_dir: Path, timeout: int):
        from memt_sglang.client import MemTSession, NativeClient, load_chat_format
        from transformers import AutoTokenizer

        self.state_dir = state_dir
        self.client = NativeClient(endpoint, api_key=os.getenv("MEMT_API_KEY"), timeout=timeout)
        tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
        self.fmt, self.parser = load_chat_format(checkpoint, tokenizer=tokenizer,
                                                 chat_template_kwargs={"enable_thinking": False})
        if self.fmt.encoding != "qwen-text-raw-v1":
            raise ValueError("This stateless provider supports the MemT Nano chat format")
        self.session_type = MemTSession
        self.caps = self.client.capabilities()
        if self.fmt.identity != self.caps.get("snapshot_identity"):
            raise ValueError("Tokenizer/config identity differs from the native service")
        info = self.client._http("/get_server_info", None)
        if Path(info["model_path"]).resolve() != checkpoint.resolve():
            raise ValueError("Server weights path differs from configured checkpoint")
        if info.get("state_directory") and Path(info["state_directory"]).resolve() != state_dir.resolve():
            raise ValueError("Native snapshot directory differs from the server")
        self.context = int(info["context_length"])
        self.server = {k: info.get(k) for k in ("served_model_name", "version", "dtype", "context_length",
                                                 "max_running_requests", "enable_deterministic_inference")}
        self.prefill = self.caps["max_prefill_tokens"]
        self.identity = self.fmt.identity

    def session(self):
        return self.session_type(self.client, self.fmt, self.parser)

    def status(self, session) -> dict:
        local = session.status()
        with self.client.lease(session.id) as lease:
            return {**local, **self.client.control(session.id, "status", lease=lease)}

    def limit(self, output: int) -> int:
        return min(self.context - output, self.prefill)

    def tokens(self, messages: list) -> tuple:
        return self.fmt.prompt(messages, thinking=False)

    def query(self, session, messages: list, out: int, temperature: float, seed: int, log: Path) -> str:
        ids = self.tokens(messages)
        if len(ids) > self.limit(out):
            raise ValueError("Model-visible prompt exceeds the native context/prefill limit")
        sampling = {"temperature": temperature, "top_p": 1.0, "sampling_seed": seed}
        event = {"time": now(), "session": session.id, "messages": messages, "input_ids": list(ids),
                 "input_tokens": len(ids), "sampling": sampling, "max_new_tokens": out}
        start = time.monotonic()
        try:
            response = self.client.query(session.id, ids, max_new_tokens=out, sampling=sampling)
            generated = response["output_ids"]
            answer, _, parsed = self.parser.parse(generated, ids, thinking=False, tools=None)
            event.update(output_tokens=len(generated), output_ids=generated, raw_output=parsed,
                         rid=response["meta_info"]["id"], finish_reason=response["meta_info"]["finish_reason"],
                         cached_tokens=response["meta_info"].get("cached_tokens"))
            return answer
        except Exception as exc:
            event.update(error=type(exc).__name__)
            raise
        finally:
            event["seconds"] = time.monotonic() - start
            append(log, event)

    def encode(self, payload: str, folder: Path, label: str, *, raw_experience: bool = False, track_writer: bool = False) -> None:
        name = f"shopping-{label}-{uuid.uuid4().hex}.safetensors"
        start = time.monotonic()
        with self.session() as writer:
            if writer.messages or self.status(writer)["has_memory"]:
                raise ValueError("Lesson writer must start empty")
            if track_writer:
                write(folder / "publication_intent.json", {
                    "session": writer.id, "snapshot": name, "epoch": self.client.capabilities()["epoch"],
                    "document_sha256": hashlib.sha256(payload.encode()).hexdigest(), "at": now(),
                })
            try:
                writer.ingest(payload)
                if writer.messages or self.status(writer)["uncommitted_turns"]:
                    raise ValueError("Pending history would contaminate lesson snapshot")
                receipt = writer.save_state(name)
            except Exception as exc:
                if getattr(exc, "uncertain", False):
                    evidence = {"session": writer.id, "snapshot": name, "transaction": getattr(exc, "transaction", None)}
                    try:
                        evidence["reconciled"] = writer.recover()
                    except Exception as recovery_error:
                        evidence["recovery_error"] = str(recovery_error)
                    write(folder / "uncertain_write.json", evidence)
                raise
            if receipt != {"publication": "published", "path": name}:
                raise ValueError("Unconfirmed snapshot publication")
        self.verify_publication(payload, folder, raw_experience, name, writer.id, time.monotonic()-start)

    def verify_publication(self, payload, folder, raw_experience, name, writer_id, elapsed):
        """Independently load and archive an existing private writer snapshot."""
        from safetensors import safe_open
        start = time.monotonic()
        path = self.state_dir / name
        archived = folder / ("experience.safetensors" if raw_experience else "lesson.safetensors")
        shutil.copyfile(path, archived)
        archived.chmod(0o400)
        with safe_open(str(archived), framework="numpy") as tensors:
            shapes = {k: {"shape": tensors.get_slice(k).get_shape(), "dtype": tensors.get_slice(k).get_dtype()}
                      for k in tensors.keys()}
        with self.session() as verifier:
            verifier.load_state(name)
            state = self.status(verifier)
            if verifier.messages or not state["has_memory"] or not state["memory_read"]:
                raise ValueError("Independent restore failed")
        sha = digest(path)
        if digest(archived) != sha:
            raise ValueError("Archived snapshot differs from native snapshot")
        write(folder / "encoding_receipt.json", {
            "native": {"publication": "published", "path": name}, "sha256": sha, "payload_sha256": hashlib.sha256(payload.encode()).hexdigest(),
            "checkpoint_identity": self.identity, "document_tokens": len(self.fmt.document(payload)),
            "chunk_tokens": self.caps["chunk_tokens"], "encoding": self.fmt.encoding, "tensors": shapes,
            "bytes": path.stat().st_size, "seconds": elapsed+time.monotonic()-start,
            "writer": writer_id, "verifier": verifier.id, "restored": state["has_memory"],
        })

    @contextmanager
    def reader(self, folder: Path, reading: bool, receipt: dict | None = None):
        start = time.monotonic()
        with self.session() as session:
            if session.messages or self.status(session)["has_memory"]:
                raise ValueError("Reader started with state")
            master = None
            if receipt is not None:
                name = receipt["native"]["path"]
                master = self.state_dir / name
                if self.identity != receipt["checkpoint_identity"] or digest(master) != receipt["sha256"]:
                    raise ValueError("Native snapshot identity or checksum mismatch")
                session.load_state(name)
            elif not reading:
                session.set_memory_read(False)
            before = self.status(session)
            if before["has_memory"] != bool(master) or before["memory_read"] != reading or session.messages:
                raise ValueError("Unexpected reader initialization")
            audit = {"session": session.id, "has_memory": before["has_memory"], "memory_read": reading,
                     "initialization_seconds": time.monotonic()-start}
            try:
                yield session
            finally:
                after = self.status(session)
                audit["unchanged_flags"] = all(before.get(k) == after.get(k) for k in
                                               ("has_memory", "memory_read", "transaction", "receipts", "status"))
                audit["before"] = {k: before.get(k) for k in ("status", "transaction", "receipts")}
                audit["after"] = {k: after.get(k) for k in ("status", "transaction", "receipts")}
                audit["pending_turns"] = after["uncommitted_turns"]
                if reading:
                    name = f"shopping-audit-{uuid.uuid4().hex}.safetensors"
                    with self.client.lease(session.id) as lease:
                        export = self.client.control(session.id, "export", lease=lease, file=name,
                                                     encoding=self.fmt.encoding)
                    copy = self.state_dir / name
                    if export.get("snapshot_id") != name:
                        raise ValueError("Unconfirmed read-only audit export")
                    if master:
                        audit["published_tensor_unchanged"] = payload_hash(copy) == payload_hash(master)
                        audit["master_unchanged"] = digest(master) == receipt["sha256"]
                    else:
                        from safetensors import safe_open
                        with safe_open(str(copy), framework="numpy") as state:
                            audit["empty_export"] = not list(state.keys())
                    audit["read_only_export"] = name
                write(folder / "memory_audit.json", audit)
                if (session.messages or session.uncertain or after["uncertain"] or not audit["unchanged_flags"]
                        or not audit.get("empty_export", True)
                        or not audit.get("master_unchanged", True) or not audit.get("published_tensor_unchanged", True)):
                    raise ValueError("Live memory audit failed")
