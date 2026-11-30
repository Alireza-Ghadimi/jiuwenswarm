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

The GB10 launcher enables native text chat in the TUI. The registered JiuwenSwarm session ID identifies its default memory. Within a TUI session, `/memt use <name>` redirects subsequent native reads and saves to the selected snapshot and enables native text chat. The footer and `/memt status` show the selection. Reopening or changing sessions returns to the session's default. A missing explicitly selected snapshot fails the turn. Listing and switching inspect local filenames and leave the tensors untouched. The Python client sends only the current user text. It opens a fresh MemT session, loads the existing snapshot if present, and asks MemT to commit the completed turn. The server atomically exports the resulting tensors under its configured state directory. Writers for the same snapshot hold a local file lock over restore, generation and export.

On a cold start the launcher creates the systemd user service `memt-gb10.service`. The user manager owns the loaded model across TUI exits. Other launchers can join an in-progress startup and reuse a healthy service. A compatible server already listening on loopback can also serve the TUI.

The TUI reports a successful save after export returns a publication receipt and the file exists locally. Incomplete turns and failed restores do not trigger export. A restore error is surfaced to the user. The GB10 helper and the server share the local state directory. Native text chat has no agent tool loop. The normal agent channel handles tool requests and slash-command workflows. User commands and restart instructions are in the [TUI quick start](../../../../../../docs/en/Quickstart_tui.md).

Native chat can mirror completed turns to an explicitly selected Hindsight bank. Mirroring starts at selection. Direct Hindsight recall and reflection take the question and bank ID, with no MemT tensor or chat transcript. Session transitions clear the bank selection. A failed Hindsight mirror records a per-turn retry in the live TUI. Retry reuses the original session, bank, answer and turn document ID. MemT generation and snapshot export occur once.
