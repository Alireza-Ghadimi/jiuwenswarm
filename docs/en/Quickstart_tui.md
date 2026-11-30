# Quick Start

> **⚠️ Version Sync**: This document should be kept in sync with [`docs/zh/Quickstart_tui.md`](../zh/Quickstart_tui.md). When updating one, please update the other.

JiuwenSwarm provides two installation methods: `pip install` or `install from source`.

## Prerequisites

- Download JiuwenSwarm code:
  ```bash
  git clone https://gitcode.com/openjiuwen/jiuwenswarm.git
  ```
- Environment dependencies:
  - Python: >=3.11
  - Node.js: >=18.0.0 (only needed for building frontend from source or for browser-use functionality; 20 LTS recommended)

**Note: Users can choose any of the following installation methods based on their needs.**

## Method 1: pip Install

Suitable for users who manage their own Python environment. Follow these steps:

- Create a virtual environment & install JiuwenSwarm

  ```bash
  # Create a virtual environment named jiuwenswarm
  python -m venv jiuwenswarm

  # Activate the jiuwenswarm virtual environment on Windows
  jiuwenswarm\Scripts\activate

  # Activate the jiuwenswarm virtual environment on Mac
  source .venv/bin/activate

  # Install JiuwenSwarm
  pip install jiuwenswarm

  # Install JiuwenSwarm-tui
  pip install jiuwenswarm-tui
  ```

- Initialize & start JiuwenSwarm

  ```bash
  # Initialize JiuwenSwarm (first time setup)
  jiuwenswarm-init

  # Start JiuwenSwarm
  jiuwenswarm-start
  ```

- start JiuwenSwarm-tui

  ```bash
  # Start JiuwenSwarm
  jiuwenswarm-tui
  ```

  You can run the command above in **multiple terminals** against the same Gateway (default `ws://127.0.0.1:19001/tui`) for parallel sessions in separate TUI windows. See the **Multi-window TUI** section in [TUI Usage Guide (zh)](../zh/TUI使用指南.md#多窗口-tui).

### `--session`: resume or create a session by id

`--session <id>` makes the TUI connect with a specific session id. After the connection is established, the TUI registers that id with AgentServer. This compatibility path deliberately bypasses the prewarm pool because the runtime identity was supplied externally.

| id state | Startup behavior | Backend RPC |
|------|------|------|
| **exists** | AgentServer preserves the persisted project/mode binding, runs the switch lifecycle, and the TUI replays history | explicit-ID `session.create` + `history.get` + `session.rename` (title) |
| **does not exist** | AgentServer validates the id, resolves the TUI project under a per-id lock, writes `metadata.json`, and starts with empty history without claiming a warm slot | explicit-ID `session.create` + `history.get` (empty) |

The explicit-ID form of `session.create` is TUI-only and idempotent. AgentServer logs that this compatibility request bypasses prewarming. It is released by `app-state.ts` `initializeBootSession` after `connection.ack` and runs once on reconnect; normal startup, `/new`, and `/clear` omit `session_id` so AgentServer allocates a new one.

**Examples**:

```bash
# First launch with an id → does not exist → created and persisted
jiuwenswarm-tui --session tui_myproj_001
# Chat a few turns in the TUI, then quit. The id is persisted to ~/.jiuwenswarm/agent/sessions/tui_myproj_001/

# Launch again with the same id → exists → resume and replay history
jiuwenswarm-tui --session tui_myproj_001
```

**Relationship with runtime `/resume`**: `--session` is the **startup-time** external-id compatibility entry and uses explicit-ID `session.create`; `/resume` is the **runtime** command for switching to an already persisted session and uses `session.switch`.

**id naming constraints** (validated by the frontend before startup; invalid ids exit immediately without entering the TUI):

| Constraint | Value | Reason |
|------|------|------|
| Max length | ≤ 128 chars | `session_id` is used directly as a directory name on disk (`~/.jiuwenswarm/agent/sessions/<id>/`); bounded by the filesystem's 255-char single-name limit, leaving headroom for the path prefix |
| Allowed chars | `A-Z a-z 0-9 . _ -` | Same charset as `generateSessionId` output (`tui_<hex>_<hex>`) |
| Forbidden chars | CJK / Unicode letters, spaces, `/ \ : * ? " < > |`, etc. | Prevents directory injection (`/` creates nested dirs → lost session) and cross-platform `mkdir` failures |

Invalid examples:

```bash
jiuwenswarm-tui --session 测试会话        # CJK chars → exits: --session <id> contains invalid characters
jiuwenswarm-tui --session "my session"    # space → same
jiuwenswarm-tui --session a/b             # slash → same
jiuwenswarm-tui --session "$(printf 'a%.0s' {1..200})"  # over 128 → length limit
```

**Without `--session`**: the frontend generates a random id (`generateSessionId` → `tui_<hex>_<hex>`), and the backend directory is lazily created only when the **first message writes history**. So launching without `--session` and quitting before sending any message leaves no backend directory and the id does not appear in `/sessions` (empty sessions do not pollute the list). Launching with `--session` creates the directory immediately, so **even without sending a message the id appears in the list** for next-time resume — a key behavioral difference.

## Method 2: Install from Source

Suitable for users who perform custom development or adaptation based on JiuwenSwarm.

### uv Installation

- Create a virtual environment with `uv`
  ```bash
  # Create a virtual environment with uv (supports any of 3.11, 3.12, 3.13, 3.14)
  uv venv --python=3.11
  # or: uv venv --python=3.12
  # or: uv venv --python=3.13
  ```

- 激活 jiuwenswarm 虚拟环境
  ```bash
  # Activate the jiuwenswarm virtual environment on Windows
  jiuwenswarm\Scripts\activate

  # Activate the jiuwenswarm virtual environment on Mac
  source .venv/bin/activate
  ```

- Run uv sync

  Navigate to the project root directory `jiuwenswarm/` and run:
  ```bash
  uv sync
  ```

- Install frontend dependencies

  Enter the frontend directory `channels/web/frontend` to install dependencies:
  ```bash
  cd channels/web/frontend
  npm install
  ```

- Run frontend service

  Two methods are available for running the frontend service:

  - Static frontend service (suitable for production deployment)
    ```bash
    npm run build
    cd ../../../
    uv run jiuwenswarm-init
    uv run jiuwenswarm-start
    ```

  - Dynamic frontend service (suitable for development and debugging)
    ```bash
    cd ../../../
    uv run jiuwenswarm-init
    uv run jiuwenswarm-start dev
    ```

  After running, you can access the JiuwenSwarm web UI.

- Install TUI dependencies
  Open one new terminal, navigate to the project root, then enter the TUI directory `channels/tui/frontend` and install dependencies:
  ```bash
  cd channels/tui/frontend
  npm install
  ```

- Start TUI

  ```bash
  npm run dev
  ```

### conda Installation

- Create a virtual environment with `conda`
  ```bash
  # Create a virtual environment with Anaconda (supports any of 3.11, 3.12, 3.13, 3.14)
  conda create -n JiuwenSwarm python=3.11
  # or: conda create -n JiuwenSwarm python=3.12
  # or: conda create -n JiuwenSwarm python=3.13
  ```

- Install Python dependencies

  Navigate to the project root directory `jiuwenswarm/` and run:
  ```bash
  # Mode 1: Development installation (recommended, facilitates code modification)
  pip install -e .

  # Mode 2: Regular installation
  pip install .
  ```
  **Note:** This installation method relies on the project's installable package (pyproject.toml) and will install `jiuwenswarm` itself by default.

- Install frontend dependencies

  Navigate to the frontend directory `channels/web/frontend` and install dependencies:
  ```bash
  cd channels/web/frontend
  npm install
  ```

- Run frontend service

  Two methods are available for running the frontend service:

  - Static frontend service (suitable for production deployment)
    ```bash
    npm run build
    cd ../../../
    jiuwenswarm-init
    jiuwenswarm-start
    ```

  - Dynamic frontend service (suitable for development and debugging)
    ```bash
    cd ../../../
    # Start directly (without using uv run)
    jiuwenswarm-init
    jiuwenswarm-start dev
    ```

  After running, you can access the JiuwenSwarm web UI.

- Install TUI dependencies
  Open one new terminal, navigate to the project root, then enter the TUI directory `channels/tui/frontend` and install dependencies:
  ```bash
  cd channels/tui/frontend
  npm install
  ```

- Start TUI

  ```bash
  npm run dev
  ```

## Native MemT chat on GB10

With the local GB10 environments and checkpoint installed, run `./run-memt-gb10-tui.sh --session my-chat`.
The first launch starts the model as the systemd user service `memt-gb10.service`. Exit the TUI with `/exit`.
You can reopen the same session or start another while the model stays loaded. The launcher also reuses an existing
JiuwenSwarm gateway. To check the model service, run `systemctl --user status memt-gb10`. To release the GPU,
run `systemctl --user stop memt-gb10`. The next launch starts the service again.

The footer shows **MemT: memory on**. Send plain text to see a live timer. The **Worked for** line beneath the reply includes time spent saving memory. **MemT memory saved** confirms the first snapshot.
Run the same command later to continue. Each turn starts a fresh native model session and reads the previous turn's
saved memory tensors. Only the current message is sent. Each chat defaults to its own memory.

Type `/memt list` to see saved memories, then `/memt use user-2` to select one by name. The footer shows the selected memory. Each completed native turn updates that snapshot, including turns sent from another chat. Use `/memt use my-chat` to switch back. Reopening or changing TUI sessions selects the new session's own memory.

Use `/memt status` to see the active session, selected memory and snapshot path under `~/.cache/mem-jiuwen/state/`
(or `$MEMT_RUNTIME_DIR/state/`). MemT saves completed text turns. Generation or storage errors appear in the TUI.
Use `/memt off` for JiuwenSwarm agent tools and attachments, and `/memt on` to return to memory chat.
Agent turns and chats from before this integration have separate histories.

### Hindsight alongside a MemT tensor

On the GB10, install the optional local service once with `./start-hindsight-gb10.sh --install`. Open the TUI with `./run-memt-gb10-tui.sh --hindsight --session my-chat`. Hindsight uses its own PostgreSQL database, CPU embeddings and reranker. Fact extraction and reflection use the local MemT model’s OpenAI-compatible endpoint. Both services stay up when a TUI closes.

| Command | Effect |
|---|---|
| `/hindsight mirror my-bank` | Use native MemT chat and also retain each subsequently saved user/assistant turn in the named Hindsight bank. Wait for both save receipts. |
| `/hindsight use my-bank` | Select a Hindsight bank for queries and turn mirroring off. Ordinary messages still follow the current chat mode. |
| `/hindsight recall <question>` | Retrieve matching facts from the selected bank. |
| `/hindsight reflect <question>` | Ask Hindsight to answer from the selected bank. Both query commands leave the bank and tensor unchanged. |
| `/hindsight status`, `/hindsight retry`, `/hindsight off` | Inspect the current bank and pending writes, retry failed Hindsight writes while the TUI is open, or deselect the bank. |

To compare memories, use a fresh chat and select the same bank. For a tensor answer use `/memt use <saved-name>` and send the question as plain text. Ordinary tensor answers update their selected snapshot. For a Hindsight answer use `/hindsight reflect <question>`. Bank and mirror selections apply to the current TUI session. Earlier conversations are excluded from mirroring.

In regular agent mode (`/memt off`), the external-memory provider uses the bank in OpenJiuwen’s server config. Set `memory.engine` to `both` (built-in + external) or `external`, `memory.external.provider` to `hindsight`, and `memory.external.hindsight.bank_id` to the intended bank. `prefetch_method: recall` injects facts before the model answers. `reflect` injects a synthesized answer. Agent mode can also use the retain, recall and reflect tools. The GB10’s local Hindsight API listens at `127.0.0.1:8890`. Use `systemctl --user status hindsight-gb10` to check it. [Original H2/H3 provider](https://github.com/raymondlin336/JWSwarm-Hindsight/tree/46c62e8354c0cd829f54d8326f8e738680ad3361)
