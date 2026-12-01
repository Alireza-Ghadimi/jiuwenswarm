"""ChatGPT-backed model transport for the existing Shopping lesson extractor."""
import json
import os
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import append, now


class ChatGPTExtractorModel:
    def __init__(self, name: str):
        self.name = name
        self.env = os.environ.copy()
        for key in ("OPENAI_API_KEY", "CODEX_API_KEY"):
            self.env.pop(key, None)
        status = subprocess.run(["codex", "login", "status"], capture_output=True, text=True,
                                env=self.env, check=True)
        if "logged in using chatgpt" not in (status.stdout + status.stderr).lower():
            raise RuntimeError("Extractor requires a ChatGPT-authenticated Codex CLI")

    @contextmanager
    def reader(self, folder: Path, reading: bool):
        if reading:
            raise ValueError("The extractor must start without memory")
        with tempfile.TemporaryDirectory() as directory:
            yield Path(directory)

    def query(self, session: Path, messages: list, out: int, temperature: float, seed: int, log: Path) -> str:
        system, *turns = messages
        if system["role"] != "system":
            raise ValueError("Expected an extractor system prompt")
        instructions = session / "instructions.txt"
        instructions.write_text(system["content"], encoding="utf-8")
        # The CLI takes a single user input. On the one allowed format repair, preserve the
        # original request, rejected response and repair instruction in their original order.
        prompt = turns[0]["content"] if len(turns) == 1 else json.dumps(turns, ensure_ascii=False)
        output = session / "reply.txt"
        output.unlink(missing_ok=True)
        command = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
                   "--sandbox", "read-only", "--json", "-m", self.name, "-c", 'forced_login_method="chatgpt"',
                   "-c", f"model_instructions_file={json.dumps(str(instructions))}", "-o", str(output), "-"]
        start = time.monotonic()
        result = subprocess.run(command, input=prompt, cwd=session, env=self.env, text=True,
                                capture_output=True, timeout=360, check=True)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        items = [e["item"]["type"] for e in events if "item" in e]
        if any(item not in ("reasoning", "agent_message") for item in items):
            raise ValueError("Extractor attempted an action outside the model call")
        completed = next(e for e in events if e["type"] == "turn.completed")
        raw = output.read_text(encoding="utf-8")
        append(log, {"time": now(), "model": self.name, "provider": "codex-chatgpt", "messages": messages,
                     "requested_sampling": {"temperature": temperature, "seed": seed, "max_tokens": out},
                     "sampling_control": "provider-managed", "usage": completed.get("usage"),
                     "seconds": time.monotonic() - start, "raw_output": raw})
        return raw
