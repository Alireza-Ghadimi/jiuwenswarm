"""Expose scoped Hindsight operations for native MemT TUI chats."""
import asyncio
from contextlib import redirect_stdout
import json
import os
import sys


async def dispatch(request: dict) -> str:
    from jiuwenswarm.agents.harness.common.memory.external_memory_builder import build_hindsight_provider

    bank = request["bank"]
    action = request["action"]
    provider = build_hindsight_provider({
        "base_url": os.getenv("HINDSIGHT_URL", "http://127.0.0.1:8890"),
        "bank_id": bank,
        "retain_async": False,
    })
    try:
        await provider.initialize(session_id=request["session"])
        if action == "retain":
            await provider.sync_turn(request["text"], request["answer"], turn_id=request["turn"])
            return f"Hindsight retained turn in bank {bank}."
        if action not in ("recall", "reflect"):
            raise ValueError("Unknown Hindsight action.")
        reply = json.loads(await provider.handle_tool_call(f"hindsight_{action}", {"query": request["text"]}))
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return reply["result"]
    finally:
        await provider.shutdown()


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            output = asyncio.run(dispatch(json.load(sys.stdin)))
        print(json.dumps({"result": output}))
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
