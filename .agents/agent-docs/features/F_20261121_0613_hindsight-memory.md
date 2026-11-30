---
id: F_20261121_0613_hindsight-memory
title: Hindsight agent memory and native MemT turn mirroring on GB10
type: F
author: Codex
author_email: codex@localhost
modules:
  - jiuwenswarm/agents/harness/common/memory
  - jiuwenswarm/server/runtime/agent_adapter
  - jiuwenswarm/channels/tui
files:
  - jiuwenswarm/agents/harness/common/memory/hindsight_memory_provider.py
  - jiuwenswarm/channels/tui/hindsight_bridge.py
  - jiuwenswarm/channels/tui/frontend/src/app-state.ts
  - start-hindsight-gb10.sh
designs: []
design_note: Port of the user-specified JiuwenSwarm Hindsight implementation to the existing native MemT deployment.
---

# Hindsight in OpenJiuwen on the GB10

The external memory builder mounts the H2/H3 provider from [JWSwarm-Hindsight](https://github.com/raymondlin336/JWSwarm-Hindsight/tree/46c62e8354c0cd829f54d8326f8e738680ad3361). The provider handles the web channel envelope and the rail allows up to 60 seconds for Hindsight prefetch. In addition to the regular agent, the GB10 TUI’s default code adapter mounts Hindsight when configured. Each ordinary agent chat appends turns to its own document in the configured bank.

Native text turns run outside those agent hooks. The TUI can mirror each successful turn into an explicitly selected bank, using the same provider with synchronous retention. Each mirrored turn has a stable document ID so the live TUI can retry a failed secondary write without generating or saving another MemT answer. Ordinary agent retention remains asynchronous. See the [TUI contract](../specs/jiuwenswarm/channels/tui/S_01_gb10-memt-chat.md) and [user commands](../../../docs/en/Quickstart_tui.md).

The GB10 uses Hindsight API and client 1.0.0, embedded PostgreSQL, CPU ONNX embeddings and FlashRank. Hindsight uses the running MemT model through its stateless chat endpoint for extraction and reflection. These are local deployment choices. Upstream benchmark scores are specific to the original configuration.

## Verification on 2026-11-20 UTC

- A live TUI writer mirrored a randomly generated locker label into a dedicated bank. Three fresh TUI readers recovered it via recall, reflection and a disposable copy of the saved tensor. The writer tensor digest stayed unchanged across those reads.
- In two regular OpenJiuwen TUI sessions with MemT chat off, Hindsight registered its three tools, indexed the first chat’s test fact and supplied it to the second chat. The answer contained the correct label and an additional attribution. The two test documents were removed from the ordinary agent bank after verification.
- The frontend build and TUI test suite passed. All 34 selected Hindsight/provider/MemT Python tests and 15 selected agent mode tests passed. The local Hindsight and MemT health checks succeeded.
