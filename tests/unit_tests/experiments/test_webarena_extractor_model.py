import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.experiments.webarena_parallel_chains import extractor_model
from scripts.experiments.webarena_shopping_rsi import lessons
from scripts.experiments.webarena_shopping_rsi.artifacts import read, records


def test_model_swap_preserves_extractor_prompts_and_format_repair(monkeypatch, tmp_path):
    attempts = []
    item = {"title": "Check", "description": "A case", "content": "Inspect the visible state."}

    def fake_run(command, **options):
        assert "OPENAI_API_KEY" not in options["env"]
        if command[1] == "login":
            return SimpleNamespace(stdout="Logged in using ChatGPT", stderr="")
        assert command[command.index("-m") + 1] == "gpt-6.2-sol"
        instructions = Path(options["cwd"]) / "instructions.txt"
        assert instructions.read_text() == "Frozen system prompt"
        attempts.append(options["input"])
        raw = "malformed" if len(attempts) == 1 else json.dumps([item])
        Path(command[command.index("-o") + 1]).write_text(raw)
        event = {"type": "turn.completed", "usage": {"output_tokens": 10}}
        return SimpleNamespace(stdout=json.dumps(event))

    monkeypatch.setenv("OPENAI_API_KEY", "unused-test-value")
    monkeypatch.setattr(extractor_model.subprocess, "run", fake_run)
    provider = extractor_model.ChatGPTExtractorModel("gpt-6.2-sol")
    result = lessons.structured(provider, tmp_path, "Frozen system prompt", "Frozen evidence", "extractor", 41)
    assert result == [item]
    assert attempts[0] == "Frozen evidence"
    repair = json.loads(attempts[1])
    assert [m["role"] for m in repair] == ["user", "assistant", "user"]
    assert repair[:2] == [{"role": "user", "content": "Frozen evidence"}, {"role": "assistant", "content": "malformed"}]
    assert read(tmp_path / "parsed.json") == [item]
    assert len(records(tmp_path / "requests.jsonl")) == 2


def test_extractor_requires_subscription_login(monkeypatch):
    monkeypatch.setattr(extractor_model.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout="API key", stderr=""))
    with pytest.raises(RuntimeError, match="ChatGPT"):
        extractor_model.ChatGPTExtractorModel("gpt-6.2-sol")
