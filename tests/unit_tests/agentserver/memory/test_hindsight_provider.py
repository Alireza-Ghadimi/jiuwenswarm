"""Hindsight registration, cross-session retrieval and TUI mirror retries."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from jiuwenswarm.agents.harness.common.memory.external_memory_builder import (
    build_external_memory_rail,
    build_hindsight_provider,
)


def test_rail_uses_selected_bank_and_only_extends_hindsight_timeout():
    from openjiuwen.harness.rails import ExternalMemoryRail
    config = {"memory": {"engine": "external", "external": {
        "provider": "hindsight", "hindsight": {"bank_id": "study", "prefetch_method": "reflect"},
    }}}
    rail = build_external_memory_rail(config, session_id="reader")
    assert rail._provider.name == "hindsight"
    assert rail.PREFETCH_TIMEOUT == 60 and ExternalMemoryRail.PREFETCH_TIMEOUT == 5
    assert rail._provider._prefetch_method == "reflect"


@pytest.mark.parametrize("method", ["recall", "reflect"])
def test_first_question_uses_selected_bank_and_unwrapped_text(method):
    async def run():
        provider = build_hindsight_provider({"bank_id": "reader-bank", "prefetch_method": method})
        provider._initialized = True
        provider._client = AsyncMock()
        provider._client.arecall.return_value = SimpleNamespace(results=[SimpleNamespace(text="maple")], chunks={})
        provider._client.areflect.return_value = SimpleNamespace(text="maple")
        text = await provider.prefetch('You receive a new message:{"content":"locker label?"}')
        assert "maple" in text
        call = getattr(provider._client, f"a{method}").await_args
        assert call.kwargs["bank_id"] == "reader-bank" and call.kwargs["query"] == "locker label?"
        provider._client.aretain_batch.assert_not_awaited()
    asyncio.run(run())


def test_mirror_retries_replace_one_document_and_agent_sessions_append():
    async def run():
        provider = build_hindsight_provider({"bank_id": "bank", "retain_async": False})
        provider._initialized = True
        provider._session_id = "conversation"
        provider._client = AsyncMock()
        provider._client.aretain_batch.return_value = SimpleNamespace(success=True, bank_id="bank")
        for args in ({"turn_id": "turn-A"}, {"turn_id": "turn-A"}, {}):
            await provider.sync_turn("cyan", "remembered", **args)
        calls = [c.kwargs for c in provider._client.aretain_batch.await_args_list]
        assert [c["document_id"] for c in calls] == ["conversation:turn-A", "conversation:turn-A", "conversation"]
        assert [c["items"][0].get("update_mode") for c in calls] == [None, None, "append"]
        assert [m["content"] for m in json.loads(calls[0]["items"][0]["content"])] == ["User: cyan", "Assistant: remembered"]
        provider._client.aretain_batch.return_value = SimpleNamespace(success=False, bank_id="bank")
        with pytest.raises(RuntimeError, match="confirm retention"):
            await provider.sync_turn("cyan", "remembered", turn_id="turn-A")
    asyncio.run(run())


@pytest.mark.parametrize("engine,name,mounted", [
    ("both", "hindsight", True),
    ("builtin", "hindsight", False),
    ("both", "mem0", False),
])
def test_code_mode_respects_external_policy(monkeypatch, engine, name, mounted):
    from jiuwenswarm.server.runtime.agent_adapter import interface_deep

    cfg = {"memory": {"engine": engine, "external": {"provider": name}}}
    monkeypatch.setattr(interface_deep, "get_config", lambda: cfg)
    instance = SimpleNamespace(register_rail=AsyncMock())
    rail = object()
    adapter = SimpleNamespace(_external_memory_rail_registered=False, _instance=instance,
                              _build_external_memory_rail=lambda: rail, _external_memory_rail=None)
    asyncio.run(interface_deep.JiuWenSwarmDeepAdapter._handle_external_memory_rail_by_config(
        adapter, only_provider="hindsight"))
    assert instance.register_rail.await_count == int(mounted)
