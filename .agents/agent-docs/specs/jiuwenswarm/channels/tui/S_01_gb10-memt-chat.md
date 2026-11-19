---
id: S_01_gb10-memt-chat
title: Native MemT text chat on GB10
type: S
author: Codex
author_email: codex@localhost
modules:
  - jiuwenswarm/channels/tui
files:
  - run-memt-gb10-tui.sh
  - jiuwenswarm/channels/tui/memt_chat.py
  - jiuwenswarm/channels/tui/frontend/src/app-state.ts
---

# Native MemT text chat on GB10

The GB10 launcher enables native text chat in the TUI. The active, registered JiuwenSwarm session ID identifies its memory. The Python client sends only the current user text. It opens a fresh MemT session, loads the existing snapshot if present, and asks MemT to commit the completed turn. The server atomically exports the resulting tensors under its configured state directory. Writers for the same snapshot hold a local file lock over restore, generation and export.

The TUI reports a successful save after export returns a publication receipt and the file exists locally. Incomplete turns and failed restores do not trigger export. A restore error is surfaced to the user. The GB10 helper and the server share the local state directory. Native text chat has no agent tool loop. The normal agent channel handles tool requests and slash-command workflows. User commands and restart instructions are in the [TUI quick start](../../../../../../docs/en/Quickstart_tui.md).
