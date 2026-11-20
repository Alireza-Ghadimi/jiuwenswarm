"""Native memory snapshot publication and per-turn prompt isolation on GB10."""

import sys
from types import ModuleType
from unittest.mock import MagicMock

import pytest

pytest.importorskip("fcntl")

from jiuwenswarm.channels.tui.memt_chat import memory_path, run_turn, saved_memory_names, snapshot_path


@pytest.fixture
def native_session(monkeypatch, tmp_path):
    monkeypatch.setenv("MEMT_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("MEMT_CHECKPOINT", str(tmp_path / "checkpoint"))
    sdk = ModuleType("memt_sglang.client")
    sdk.NativeClient = MagicMock()
    sdk.load_chat_format = MagicMock(return_value=("format", "parser"))
    sdk.MemTSession = MagicMock()
    transformers = ModuleType("transformers")
    transformers.AutoTokenizer = MagicMock()
    monkeypatch.setitem(sys.modules, "memt_sglang.client", sdk)
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    return sdk.MemTSession


def test_existing_snapshot_supplies_previous_context(native_session):
    path = snapshot_path("existing")
    path.parent.mkdir()
    path.write_bytes(b"existing test snapshot")
    session = native_session.return_value.__enter__.return_value
    session.chat.return_value = {"answer": "Velmora", "turn_completed": True, "memory_updated": True}
    session.save_state.return_value = {"path": path.name, "publication": "published"}

    reply = run_turn(path, "What was her name?")

    assert native_session.call_args.kwargs == {"state": path.name}
    session.chat.assert_called_once_with("What was her name?", enable_thinking=False, enable_memory=True, return_dict=True)
    session.save_state.assert_called_once_with(path.name, overwrite=True)
    assert reply["saved"] and reply["restored"] and reply["answer"] == "Velmora"


def test_truncated_answer_does_not_publish(native_session):
    path = snapshot_path("fresh")
    session = native_session.return_value.__enter__.return_value
    session.chat.return_value = {
        "answer": "Partial reply", "turn_completed": False, "memory_updated": False, "finish_reason": "length",
    }

    reply = run_turn(path, "Write a story.")

    assert native_session.call_args.kwargs == {"state": None}
    session.save_state.assert_not_called()
    assert reply["answer"] == "Partial reply" and not reply["saved"] and not path.exists()
    assert "length" in reply["warning"]


def test_preserves_answer_when_save_is_unconfirmed(native_session):
    path = snapshot_path("export-failure")
    session = native_session.return_value.__enter__.return_value
    session.chat.return_value = {"answer": "Okay", "turn_completed": True, "memory_updated": True}
    session.save_state.side_effect = RuntimeError("disk full")

    reply = run_turn(path, "Remember this")

    session.save_state.assert_called_once_with(path.name, overwrite=False)
    assert reply["answer"] == "Okay" and not reply["saved"]
    assert "disk full" in reply["warning"]


def test_failed_restore_does_not_replace_existing_snapshot(native_session):
    path = snapshot_path("broken")
    path.parent.mkdir()
    path.write_bytes(b"original contents")
    native_session.side_effect = ValueError("Snapshot model/encoding/format identity mismatch")

    with pytest.raises(ValueError, match="identity mismatch"):
        run_turn(path, "Continue")

    assert path.read_bytes() == b"original contents"
    assert native_session.call_count == 1


def test_distinct_session_paths_stay_in_state_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("MEMT_RUNTIME_DIR", str(tmp_path))
    sessions = ["my-chat", "my.chat", "x" * 128, "../my-chat"]
    paths = {snapshot_path(session) for session in sessions}
    assert len(paths) == len(sessions)
    assert all(path.parent == tmp_path / "state" and path.suffix == ".safetensors" for path in paths)


def test_saved_memories_can_be_selected_from_another_session(monkeypatch, tmp_path):
    monkeypatch.setenv("MEMT_RUNTIME_DIR", str(tmp_path))
    directory = tmp_path / "state"
    assert saved_memory_names(directory) == []
    directory.mkdir()
    own = snapshot_path("my-chat")
    other = snapshot_path("user-2")
    long_name = "x" * 128
    hashed = snapshot_path(long_name)
    for path in [own, other, hashed, directory / "unrelated.safetensors", other.with_suffix(".lock")]:
        path.touch()
    (directory / "tui-link.safetensors").symlink_to(other)

    handle = "#" + hashed.stem.removeprefix("tuihash-")
    assert saved_memory_names(directory) == [handle, "my-chat", "user-2"]
    assert memory_path("my-chat", None) == own
    assert memory_path("my-chat", "user-2") == other
    assert memory_path("my-chat", handle) == memory_path("my-chat", long_name) == hashed
    with pytest.raises(ValueError, match="Invalid memory name"):
        memory_path("my-chat", "../user-2")


def test_explicit_missing_memory_blocks_generation(native_session):
    path = memory_path("my-chat", "user-2")
    with pytest.raises(FileNotFoundError, match="Selected memory"):
        run_turn(path, "Remember this", require_existing=True)
    native_session.assert_not_called()
    assert not path.exists()
