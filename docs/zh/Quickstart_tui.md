# 快速开始

> **⚠️ 版本同步**: 本文档应与英文版 [`docs/en/Quickstart_tui.md`](../en/Quickstart_tui.md) 保持同步。更新一版时请同时更新另一版。

JiuwenSwarm提供两种安装方式：`pip安装`或`源码安装`。

更完整的终端命令、Slash 指令与 Code 模式说明见 **[TUI 使用指南](TUI使用指南.md)**。

安装前准备：
- JiuwenSwarm代码下载
  ```bash
  git clone https://gitcode.com/openjiuwen/jiuwenswarm.git
  ```
- 环境依赖：
  - python：>=3.11
  - nodejs：>=18.0.0（仅源码前端构建或 browser-use 功能需要，推荐 20 LTS）

**注意：用户可根据自己实际需要，基于以下任意一种方案安装。**

## **方式一：pip安装**  

​适合自行管理Python环境的用户。具体操作如下：
- 创建虚拟环境 & 安装 jiuwenswarm 项目

  ```bash
  # 创建名为 jiuwenswarm 的虚拟环境
  python -m venv jiuwenswarm

  # Windows 激活 jiuwenswarm 虚拟环境
  jiuwenswarm\Scripts\activate

  # Mac 激活 jiuwenswarm 虚拟环境
  source .venv/bin/activate

  # 安装 jiuwenswarm
  pip install jiuwenswarm

  # 安装 jiuwenswarm-tui
  pip install jiuwenswarm-tui
  ```

- 初始化 & 启动 jiuwenswarm 项目

  ```bash
  # 初始化 JiuwenSwarm (首次启动)
  jiuwenswarm-init

  # 启动 JiuwenSwarm
  jiuwenswarm-start
  ```

- 启动 jiuwenswarm-tui 项目
  ```bash
  # 另打开终端界面，启动 JiuwenSwarm-tui
  jiuwenswarm-tui
  ```

  可在**多个终端**重复执行上述命令，连接同一 Gateway（默认 `ws://127.0.0.1:19001/tui`），实现多窗口并行会话。详见 [TUI 使用指南 — 多窗口 TUI](TUI使用指南.md#多窗口-tui)。

## **方式二：源码运行** 

​适合基于JiuwenSwarm进行二次开发适配的用户。

### `uv`方式安装
- 使用`uv`新建虚拟环境
  ```bash
  # 使用uv新建虚拟环境（支持 3.11–3.14 任一版本）
  uv venv --python=3.11
  # 或 uv venv --python=3.12
  # 或 uv venv --python=3.13
  ```

- 激活 jiuwenswarm 虚拟环境
  ```bash
  # Windows 激活 jiuwenswarm 虚拟环境
  jiuwenswarm\Scripts\activate

  # Mac 激活 jiuwenswarm 虚拟环境
  source .venv/bin/activate
  ```

- 执行uv同步操作
  
  进入项目根目录`jiuwenswarm/`执行：
  ```bash
  uv sync
  ```

- 安装前端依赖

  进入前端目录 `channels/web/frontend` 安装依赖：
  ```bash
  cd channels/web/frontend
  npm install
  ```

- 运行前端服务

  可以采取两种方式运行前端服务：
  - 静态运行前端服务（适合生产环境部署）
    ```bash
    npm run build
    cd ../../../
    uv run jiuwenswarm-init
    uv run jiuwenswarm-start
    ```

  - 动态运行前端服务（适合开发调试）
    ```bash
    cd ../../../
    uv run jiuwenswarm-init
    uv run jiuwenswarm-start dev
    ```

  运行完成后即可在网页前端访问JiuwenSwarm服务。

- 安装TUI依赖
  另外打开新终端界面，进入项目根目录后，再进入 TUI 目录 `channels/tui/frontend` 安装依赖：
  ```bash
  cd channels/tui/frontend
  npm install
  ```

- 运行TUI

  ```bash
  npm run dev
  ```

  可在多个终端重复运行 TUI，连接同一 Gateway 实现多窗口并行会话（详见 [TUI 使用指南 — 多窗口 TUI](TUI使用指南.md#多窗口-tui)）。

### `conda`方式安装
- 使用`conda`新建虚拟环境
  ```bash
  # 使用Anaconda新建虚拟环境（支持 3.11–3.14 任一版本）
  conda create -n JiuwenSwarm python=3.11
  # 或 conda create -n JiuwenSwarm python=3.12
  # 或 conda create -n JiuwenSwarm python=3.13
  ```
- 安装python依赖
  
  进入项目根目录`jiuwenswarm/`执行：
  ```bash
  # 模式1：开发模式安装（推荐，便于修改代码）
  pip install -e .

  # 模式2：普通安装
  pip install .
  ```
  **注意：** 该安装方式依赖项目的可安装包（pyproject.toml），同时会默认安装`jiuwenswarm`自己。

- 安装前端依赖

  进入前端目录 `channels/web/frontend` 安装依赖：
  ```bash
  cd channels/web/frontend
  npm install
  ```

- 运行前端服务

  可以采取两种方式运行前端服务：
  - 静态运行前端服务（适合生产环境部署）
    ```bash
    npm run build
    cd ../../../
    jiuwenswarm-init
    jiuwenswarm-start
    ```

  - 动态运行前端服务（适合开发调试）
    ```bash
    cd ../../../
    # 直接启动（不使用 uv run）
    jiuwenswarm-init
    jiuwenswarm-start dev
    ```

  运行完成后即可在网页前端访问JiuwenSwarm服务。

- 安装TUI依赖
  另外打开新终端界面，进入项目根目录后，再进入 TUI 目录 `channels/tui/frontend` 安装依赖：
  ```bash
  cd channels/tui/frontend
  npm install
  ```

- 运行TUI

  ```bash
  npm run dev
  ```

  可在多个终端重复运行 TUI，连接同一 Gateway 实现多窗口并行会话（详见 [TUI 使用指南 — 多窗口 TUI](TUI使用指南.md#多窗口-tui)）。
---

## 在 GB10 上使用原生 MemT 对话记忆

安装本地 GB10 环境和模型权重后，运行 `./run-memt-gb10-tui.sh --session my-chat`。
首次启动会通过 systemd 用户服务 `memt-gb10.service` 加载模型。用 `/exit` 退出 TUI 后，
模型继续运行，可以重新打开原会话或创建新会话。启动器也会复用已运行的 JiuwenSwarm 网关。
运行 `systemctl --user status memt-gb10` 查看模型服务状态，运行 `systemctl --user stop memt-gb10`
停止服务并释放 GPU。下次运行启动器时会重新启动服务。

底栏显示 **MemT: memory on**。发送文本后，底栏会实时显示已用时间。回复下方的 **Worked for** 显示本轮总耗时，包含保存记忆的时间。首次保存成功后会显示 **MemT memory saved**。
下次运行同一命令即可继续。每一轮都会创建新的原生模型会话，读取上一轮保存的记忆张量，只发送本轮文本。
每个会话默认使用自己的记忆。

输入 `/memt list` 查看已保存的记忆，再输入 `/memt use user-2` 按名称切换。底栏会显示所选记忆。
之后每轮完成的原生对话都会更新所选快照。输入 `/memt use my-chat` 可切回。重新打开或切换 TUI 会话时会默认使用该会话自己的记忆。

输入 `/memt status` 查看当前会话、所选记忆及快照路径。默认目录为 `~/.cache/mem-jiuwen/state/`，也可使用
`$MEMT_RUNTIME_DIR/state/`。MemT 保存已完成的文本对话轮次，生成或存储失败会在界面中提示。
输入 `/memt off` 使用 JiuwenSwarm 智能体工具和附件，输入 `/memt on` 返回记忆对话。
智能体模式以及集成前的对话拥有各自的历史记录。

## 返回导航

- [返回文档首页](../README.md)
- [返回项目首页](../../README_CN.md)

### 同时使用 Hindsight 和 MemT

在 GB10 首次运行 `./start-hindsight-gb10.sh --install`，再用 `./run-memt-gb10-tui.sh --hindsight --session my-chat` 打开 TUI。Hindsight 使用独立的 PostgreSQL、CPU 嵌入模型和重排序模型，事实提取与反思使用本机的 MemT 模型服务。

输入 `/hindsight mirror my-bank` 后，后续成功保存的 MemT 对话轮次也会写入该 Hindsight 记忆库。界面分别报告两个系统的保存结果。`/hindsight use my-bank` 选择记忆库并关闭镜像。输入 `/hindsight recall 问题` 查询事实，或用 `/hindsight reflect 问题` 根据库中的事实生成回答。这两个查询都不会更新记忆库或张量。`/hindsight status` 查看状态，`/hindsight retry` 在当前 TUI 重试未确认的写入，`/hindsight off` 取消选择。新会话需要重新选择记忆库。要从张量回答，使用 `/memt use 名称` 并正常发送消息。

普通智能体模式（`/memt off`）使用服务端配置。将 `memory.engine` 设为 `both` 或 `external`，`memory.external.provider` 设为 `hindsight`，在 `memory.external.hindsight` 中指定 `bank_id` 和 `prefetch_method`（`recall` 或 `reflect`）。智能体可自动保留对话并在回答前检索，也可以调用 retain、recall、reflect 工具。
