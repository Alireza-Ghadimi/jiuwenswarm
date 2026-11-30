# Server Codex prompt: WebArena Shopping lesson representation experiment

You are working on the user's server. Implement and smoke-test the experiment below, then report the implementation, evidence, results, and remaining blockers to the user. This document is an implementation handoff, not a claim that the experiment has already been implemented or run.

## 1. Objective and authorized scope

Test same-task retries on **WebArena Shopping** with one frozen MemT actor checkpoint under three conditions:

1. `no_lessons`: empty native memory and no lessons in the prompt.
2. `text_lessons`: empty native memory and the extracted lesson bundle in the system prompt.
3. `tensor_lessons`: the exact same lesson bundle ingested into a saved MemT tensor, loaded as initial memory, with no lesson text in the evaluation prompt.

For each task, first collect a separate no-memory initial attempt, then judge that attempt and extract its lessons once. Freeze that lesson bundle. All three retries start again from the same original website state and use the same task, actor weights, harness, action interface, observation processing, and generation settings.

The scientific question is: **Given identical lessons, how much of their behavioral benefit survives native tensor encoding, and at what cost?**

Implement the runner, native MemT adapter, lesson pipeline, evaluation, artifacts, targeted tests, and a small real smoke test. Do not automatically run all 187 Shopping tasks. Do not implement cross-task transfer, retrieval experiments, online lesson updates, fine-tuning, tensor averaging, or changes to the general JiuwenSwarm RSI engine in this phase. Keep extension points for later transfer, but finish the bounded experiment first.

Same-task lesson reuse is intentional here. Label results as **same-task retry adaptation**, not held-out transfer, a reproduction of the paper's streaming benchmark, or demonstrated recursive self-improvement.

## 2. Repositories and references

User repositories:

- JiuwenSwarm: https://github.com/Alireza-Ghadimi/jiuwenswarm
- Nested MemT: https://github.com/Alireza-Ghadimi/MemT-1.0
- Work on branch **`develope-rsi`**, preserving that exact spelling, in both repositories.
- Expected server layout is `~/Mem-Jiuwen/` with `~/Mem-Jiuwen/memt-1.0/` as an independent nested Git repository, not a registered submodule. Discover the actual paths before operating.

Upstream references:

- **ReasoningBank code:** https://github.com/google-research/reasoning-bank
- Paper: https://arxiv.org/pdf/2509.25140
- Implementation appendix: https://arxiv.org/html/2509.25140v2#A1.SS2
- BrowserGym: https://github.com/ServiceNow/BrowserGym
- WebArena: https://github.com/web-arena-x/webarena
- WebArena setup referenced by ReasoningBank: https://github.com/gasse/webarena-setup/tree/main/webarena
- MemT agentic application: https://arxiv.org/html/2610.26825v5#S7

Reference revisions inspected when writing this handoff:

| Repository | Commit |
| --- | --- |
| User JiuwenSwarm | `ff4e5252cc87c81b3bb4ad30ced746a662ead704` |
| User MemT | `ec533b68b0933d7638b277f78b223424476ae6cb` |
| ReasoningBank | `ed80611788292ea739f1effd31f16c53823b8a0d` |

These identify inspected interfaces, not a command to reset the user's working tree. Record the revisions actually used. Prefer the pinned ReasoningBank revision for reproducibility; document any necessary changes. Its `main` can change.

Read repository `AGENTS.md`, `AGENTS.local.md` if present, applicable module instructions, and the relevant local development skills before editing. Preserve unrelated work. Inspect status and branches in both repositories independently. If `develope-rsi` is not present on the server, fetch available remote branches and create the local branch from the appropriate verified base; do not discard changes or create a second nested clone over existing work. This prompt may be the first remote publication of the JiuwenSwarm branch; do not assume the MemT branch has already been pushed.

Do not initialize or commit the nested repository as a submodule or vendor its full contents into JiuwenSwarm. Keep changes in the repository that owns them. No force-push, merge into default branches, email/Slack notifications, or restart of unrelated benchmark queues. Implementation commits can remain local for review; report both repositories' commits/diffs and do not assume this handoff authorizes publishing further code.

## 3. Inspect and reuse the existing integration

In the user checkout, inspect these existing files before implementing:

- `memt-1.0/inference/README.md`
- `memt-1.0/inference/memt_sglang/client/session.py`
- `memt-1.0/inference/memt_sglang/client/native.py`
- `memt-1.0/inference/memt_sglang/client/chat_format.py`
- `memt-1.0/inference/memt_sglang/protocol/`
- `memt-1.0/inference/start_memt_nano_gb10.sh`
- `jiuwenswarm/channels/tui/memt_chat.py`
- `docs/en/experiments/LongMemEval-V2-MemT/probe.py`
- `docs/en/RSI.md` and the existing RSI module contracts, to avoid interfering with that separate subsystem.

The inspected MemT client exposes `NativeClient`, `MemTSession`, `load_chat_format`, `ingest`, `save_state`, `load_state`, `set_memory_read`, `status`, `chat`, and `submit_tool_results`. Native endpoints include `/memt/capabilities`, `/memt/control`, and `/generate`. Verify them against the server's actual revision.

Important existing behavior:

- `MemTSession.ingest(document)` writes a document without generating an assistant response. It also commits any pending history, so use a **fresh writer session with no conversation**.
- `save_state()` commits pending turns before exporting. It is safe immediately after fresh document ingestion, but must **not** be used on an evaluation actor merely to inspect its memory.
- `load_state()` imports memory, clears local history, and enables reading. A snapshot restores memory, not the transcript or KV cache.
- `chat(..., enable_memory=False)` disables automatic writes; it does **not** disable reading a loaded state. Reading is controlled separately.
- `close()` does not automatically save memory.
- The TUI helper currently uses `enable_memory=True` and saves after a turn. **Do not reuse that helper unchanged for evaluation.**

ReasoningBank files to inspect at the pinned revision:

- `WebArena/run.py`
- `WebArena/agents/legacy/agent.py` and `dynamic_prompting.py`
- `WebArena/agents/legacy/utils/chat_api.py`
- `WebArena/autoeval/evaluate_trajectory.py`, `evaluator.py`, and `prompts.py`
- `WebArena/induce_memory.py`
- `WebArena/prompts/memory_instruction.py`
- `WebArena/memory_management.py`
- `WebArena/config_files/generate_config_files.py`
- `third_party/webarena/`

Use the real ReasoningBank/BrowserGym action and evaluation integration as the starting point. `agents/basic/agent.py` is a demonstration, whereas the inspected `run.py` uses the legacy `GenericAgent`. Do not substitute a different toy browser agent and label it the same harness.

Upstream scripts contain hard-coded cloud projects, paths, model choices, context budgets, and shared memory files. Do not run `run.sh` or `pipeline_memory.py` blindly. Build a controlled wrapper/adapter with checked subprocess failures, isolated artifact paths, configurable providers, and bounded execution. Preserve upstream license notices for adapted code and document the patches.

## 4. Server preflight and WebArena environment

Discover the existing checkpoint, Python environments, MemT service, GPU memory, Docker/compatible container runtime, and any existing WebArena installation. Reuse compatible installations without upgrading or rebuilding the entire working stack unnecessarily.

Known defaults from the inspected GB10 scripts are hints, not guaranteed current facts:

- `MEMT_RUNTIME_DIR`: `~/.cache/mem-jiuwen`
- checkpoint: `$MEMT_RUNTIME_DIR/checkpoint`
- MemT Python: `$MEMT_RUNTIME_DIR/memt-venv/bin/python`
- native MemT server: `http://127.0.0.1:30000`
- snapshots: `$MEMT_RUNTIME_DIR/state`
- model label: `MemTensor/MemT-1.0-Nano`
- the launcher limits running requests to one and live sessions per rank to two.

Use separate logical sessions serially; two experimental conditions do not require two simultaneous model replicas. Close sessions promptly. Verify native capabilities and model/tokenizer identity rather than inferring memory support from an OpenAI-compatible endpoint.

Use isolated WebArena benchmark services. Shopping means the storefront (`sites == ["shopping"]`), **not** `shopping_admin` or multi-site tasks. The paper reports 187 Shopping tasks. Enumerate the pinned task configs, record IDs and count, and explain any discrepancy instead of forcing a count. ReasoningBank vendors annotation and evaluator patches; record whether using that version or upstream WebArena, and use one consistent version across all conditions. Verify actual imported module paths to ensure the intended patched evaluator is active.

Set endpoint variables from discovered deployment addresses. Do not copy the reference script's Google project ID or localhost ports as assumptions. Do not enable paid cloud models or download a replacement checkpoint as an unnoticed fallback. Missing provisioning, credentials, incompatible CPU architecture, or insufficient resources should produce a concrete blocker report after completing independent implementation work.

### Environment reset is mandatory

A fresh browser context or `env.reset()` alone is not proof that the website database has reset. Shopping actions can mutate carts, wishlists, reviews, account state, or orders.

Before the initial attempt and **every retry**, restore an identical clean benchmark application/database baseline, rebuild the required authenticated browser state, and start a fresh browser context. Use supported resets or isolated instances with a documented snapshot restore. Capture reset commands/receipts, image and data revisions, account identity without credentials, and observable starting-state checks. Verify the reset mechanism with a controlled reversible mutation in the disposable benchmark environment.

Evaluate each trajectory before the next reset, since evaluation may inspect the resulting site state. If reliable application-state reset is unavailable, report the real comparison as blocked; do not claim paired scores are comparable. Do not reset a shared application that is serving another experiment.

## 5. Exact per-task protocol

### A. Initial attempt: `source_no_lessons`

Restore the baseline website state. Start a fresh MemT actor session, with no loaded state, no lessons, no earlier task transcript, and no cross-task memory. Disable memory writes. Run the task using the chosen BrowserGym harness and save the complete observable trajectory: task intent, observations, generated action text, parsed actions, tool results/errors, final response, termination reason, and any model-visible reasoning text already produced by the harness.

Use the official benchmark evaluation for the recorded task outcome. Save this result separately; do not expose hidden answer references, evaluator functions/configuration, database truth, or the official reward to the actor, judge, or extractor in the default protocol.

### B. Judge, then extractor: run once

Use the **same MemT checkpoint** for actor, judge, and extractor by default, in separate fresh sessions. They may share one model server, but must not share conversation state or native memory. Judge and extractor sessions must have empty memory, reading disabled, writes disabled, and close without saving.

1. Adapt ReasoningBank's text judge prompt to the actual task intent, observable history, final observation, and final response. Obtain a structured `success`/`failure` prediction and explanation. Do not pass benchmark gold labels. Distinguish this proxy judgment from official evaluation in every artifact.
2. Feed the source trajectory and that frozen judgment to the appropriate ReasoningBank successful/failed extraction prompt. Extract **at most three lessons**, each with `title`, `description`, and `content`.
3. Preserve the raw judge and extractor inputs/outputs, parser results, timing, settings, and hashes. Request concrete transferable guidance rather than task-specific answers or product names, following the upstream prompts. Record any incidental task-specific detail that remains; do not silently rewrite lessons after seeing retries.

Default judge temperature: `0.0`. Default extractor temperature: `1.0`, matching the paper's implementation. Use bounded output lengths. A malformed response permits at most one logged formatting repair with the same model; do not silently switch to a stronger judge or extractor. Unsupported model formats, unresolved judge output, or invalid/empty lessons must be recorded as pipeline failures or explicitly uninformative cases, not silently dropped or converted to successful trials.

Ground-truth-assisted lesson extraction, if later requested, must be a separately named diagnostic configuration. It is not the default and must not be mixed into the main results.

### C. Freeze the canonical lesson text and encode it

Parse lesson boundaries structurally. Upstream code's splitting on blank lines is not a sufficient schema validator. Preserve item order and extracted text. Serialize one deterministic UTF-8 `lessons.txt` payload using all three fields for each item. Record the serialization version and SHA-256. This full-field representation is an explicit adaptation; do not claim byte-for-byte equivalence to every upstream prompt template.

Use **one tensor for the entire lesson bundle from this one source experience**. Do not encode the task trajectory, source answer, benchmark gold answer, judge explanation, other experiences, or retry outcomes. Do not create separate tensors for individual lessons, average tensors, or use the previous LongMemEval residual router in this experiment.

The textual condition embeds this exact `lessons.txt` payload in its system instruction. The memory writer ingests the exact same string. Role framing and checkpoint-native memory markers may necessarily differ; record them as part of the representation treatment. Do not add extra substantive guidance to only one condition.

Illustrative API sequence, to verify against the installed revision:

```python
client = NativeClient(memt_url)
chat_format, parser = load_chat_format(
    checkpoint,
    tokenizer=tokenizer,
    chat_template_kwargs={"enable_thinking": False},
)

with MemTSession(client, chat_format, parser) as writer:
    assert not writer.messages
    assert not writer.status()["has_memory"]
    writer.ingest(lesson_text)  # Document ingestion, not chat + an acknowledgement.
    assert not writer.messages
    receipt = writer.save_state(snapshot_filename)
    assert receipt["publication"] == "published"
    assert receipt["path"] == snapshot_filename
```

Use collision-resistant, run/task-specific `.safetensors` filenames supported by the native API. Paths passed to the API are server-side snapshot names; do not assume an arbitrary client path is accepted. Record checkpoint/config/tokenizer identity, document token count, ingestion chunk policy, tensor shape/dtype, bytes, SHA-256, and export receipt. Respect advertised limits; do not assume the 2048-token internal write chunk is the maximum document size.

Verify that an independent fresh session can load the saved snapshot with `has_memory=True`, empty conversation history, and memory reading enabled. Keep the master lesson snapshot immutable throughout evaluation. A recall probe, if used, must run in a disposable session with writes disabled, and must not become additional lesson content or a task-selection criterion.

### D. Three independent same-task retries

For each retry condition, reset the website to the same original baseline and start a fresh actor session:

| Condition | Initial state | System-prompt lesson payload | Native writes during task |
| --- | --- | --- | --- |
| `no_lessons` | Empty | None | Disabled |
| `text_lessons` | Empty | Exact frozen `lessons.txt` | Disabled |
| `tensor_lessons` | Load the matching lesson snapshot | None | Disabled |

Use memory reading enabled in all three actor conditions, with verified empty memory in the first two, so the backbone/read policy is consistent. Verify that empty memory produces no residual lesson contribution. A reading-disabled baseline can be a separately labeled diagnostic, not a silent replacement of the primary empty-state condition.

For all actor calls use the equivalent of `enable_memory=False`; loaded memory remains readable. Do not call `commit_history`, `ingest`, or `save_state` during or after an evaluation trajectory. Keep the loaded state fixed for the whole task. The actor still needs ordinary within-task observation/action history; disable **persistent native writes**, not normal task context.

Base instructions, observation transformations, action descriptions/parser, stopping rules, context policy, and model settings must be common across conditions. Text lessons should remain present on every decision where the system prompt is reconstructed; native memory should remain loaded on every decision. Do not put lesson text, the source attempt, or judge feedback into the tensor condition's visible prompt. Do not make the tensor actor enumerate hidden lesson items as a mandatory format requirement. Use one common neutral instruction about applying relevant available guidance, rather than giving one arm extra planning steps.

Use the upstream supported browser action space and parser. A native MemT provider adapter must preserve the input messages/roles expected by that harness. If the harness already reconstructs the complete task transcript for every decision, do not append that full transcript again to a history-retaining `MemTSession`. Choose and document either a correct incremental session adapter or a stateless-query adapter over an immutable loaded state. Inspect the actual formatted token inputs to verify history is present exactly once. Do not silently replace the action grammar with unrelated function-calling tools.

The initial source attempt is **not** the `no_lessons` retry. It is a separate fourth trajectory. All retries get a fresh attempt budget. No condition can see the other retries' outcomes or generate additional lessons during comparison.

## 6. Sampling, budgets, ordering, and context

Make settings configurable and record effective values, not just requested values. Suggested initial smoke defaults:

- Three preselected Shopping task IDs, one source attempt per task, and one retry per condition: **12 browser episodes total**, plus three judge calls, three extraction calls, and three tensor encodings. Bounded formatting repairs are counted separately.
- Select the first three available Shopping tasks from different `intent_template_id` values in sorted task-ID order, before observing model outcomes. If fewer distinct templates exist, use sorted IDs and disclose this. Do not select tasks because MemT wins or because the initial attempt fails.
- Actor temperature `0.7`, top-p `1.0`, thinking disabled, maximum 1024 new tokens per model call, maximum 20 BrowserGym steps per episode. These are engineering-smoke settings, not a reproduction of the paper's full budgets.
- Limit parser-repair model calls to two per decision and count them. Apply the same policy to all conditions. Distinguish infrastructure/network retries from extra reasoning attempts.
- Judge maximum output 1024 tokens; extractor maximum output 2048 tokens. Preserve the selected extractor output once valid.
- Use a distinct seed for the source attempt and a shared retry seed across the three conditions. Record support and actual propagation of seeds; do not promise bitwise determinism if the serving backend cannot provide it.
- Run serially. Rotate the order of the three conditions across the three tasks using a fixed, recorded schedule to reduce order/warm-cache bias.
- Bound each model request, each episode, and the overall smoke job; suggested limits are 180 seconds per model request, 20 minutes per episode, and three hours for the live smoke stage. Report reached limits without silently extending into a full evaluation.

Read actual context/prefill limits from the server. The inspected launcher has a 32768-token context and a smaller prefill limit, while upstream ReasoningBank uses much larger cloud-model budgets. Do not copy those upstream budgets. Implement a common, deterministic observation/history budget that reserves output space and room for the text lessons. For the primary quality comparison, hold the available task-history policy constant across all conditions; do not let the tensor arm see extra history merely because its prompt is shorter. Do not silently drop or summarize lessons. Log any task-history truncation and the exact model-visible input.

Judge/extractor histories must also fit the context. Preserve relevant observations and the final outcome, not just empty reasoning fields. If bounding is necessary, apply a documented deterministic transformation once before producing the shared lessons. Save both the original observable trajectory and the transformed extractor input. If required information cannot fit reliably, report a blocked/invalid case rather than conceal it.

## 7. Implementation shape and artifacts

Use a small, testable experiment package or script set in JiuwenSwarm rather than modifying its production RSI controller. A suitable location is `scripts/experiments/webarena_shopping_rsi/`, with documentation in this directory and targeted tests under the repository's test hierarchy. Adapt to existing conventions if they provide a better home, and report the actual locations. These are proposed paths, not existing commands.

Provide stages or equivalent CLI commands for:

- `preflight`: inspect resources, identities, dependencies, website availability, evaluator/provider readiness, reset support, and selected task list.
- `collect`: initial no-lesson source attempts.
- `extract`: judge and extract each source experience once.
- `encode`: create and independently verify lesson tensors.
- `retry`: execute specified conditions with paired task IDs, environment resets, and fixed lesson artifacts.
- `report`: build comparisons from saved results without rerunning inference.
- `smoke`: execute the bounded end-to-end protocol.

A unified CLI with subcommands is fine. Support explicit task IDs, output root, run ID, MemT endpoint/checkpoint, conditions, seeds, budgets, resume, and dry-run. Dry-run must not launch paid inference or reset a live service. Fail fast on unknown flags, missing snapshots, incompatible checkpoint identity, malformed lessons, or unverified reset configuration. Never silently substitute text for a missing tensor.

Use an experiment-specific runtime/output location outside tracked source by default, for example a new folder under `~/Documents/WebArenaShopping-RSI/`. Keep large snapshots and full runtime traces out of Git. Existing LongMemEval artifacts and services must remain untouched.

Suggested artifact structure:

```text
<output-root>/<run-id>/
  manifest.json
  preflight.json
  tasks.json
  source/<task-id>/
    trajectory.jsonl
    result.json
    official_evaluation.json
  lessons/<task-id>/
    judge_input.json
    judge_output.json
    extractor_input.json
    extractor_raw.txt
    lessons.json
    lessons.txt
    encoding_receipt.json
  snapshots/<task-id>/
    lesson.safetensors                 # archived copy/reference to server snapshot
    metadata.json
  retries/<task-id>/<condition>/<repeat>/
    reset_receipt.json
    trajectory.jsonl
    requests.jsonl
    result.json
    official_evaluation.json
    memory_audit.json
  summary.json
  summary.csv
  REPORT.md
```

Record run/repository/dependency/container revisions, checkpoint and tokenizer identity, task/config version, intent/template ID, source experience ID, lesson hash, snapshot hash, model/session identifiers, seeds/settings, condition order, initial-state evidence, start/end timestamps, costs, and failure categories. Do not log authentication headers, API keys, browser cookies, or private server configuration. Raw observations and model-visible content belong in local experiment artifacts, not public Git commits.

Resume must reuse completed source attempts, judgments, extracted lessons, and encodings only when input hashes and configuration identities match. Do not regenerate lessons opportunistically for a weak condition. Mark partial attempts and uncertain writes explicitly. Native uncertain transactions must be reconciled before further writes; never blindly replay ingestion after a lost acknowledgement. Missing data is not a successful or zero-cost run.

## 8. Evaluation and analysis

Use the pinned WebArena/BrowserGym task evaluator as the primary success measure. The LLM judge used for lesson extraction is a separate component and must not replace benchmark evaluation. Inspect whether particular official evaluators invoke an LLM for fuzzy matching; record the evaluator provider/settings and keep them fixed. If those dependencies are unavailable, report evaluation as blocked/unknown rather than substituting a self-judged success rate.

Report per task and condition:

- Official success/reward and termination reason.
- Source attempt outcome and source judge prediction, separately.
- Environment steps, individual browser actions where relevant, model calls, parser errors/repairs, and stop/timeout/context-limit events.
- Actual input/output tokens, latency, snapshot-load time, and total episode wall time.
- Lesson extraction and tensor encoding time/cost separately from retry serving cost.
- Snapshot bytes and local memory/storage measurements when available.
- A qualitative check of whether the relevant source mistake recurred; label automated/model assessments separately from official scoring.

The main paired comparisons are `text_lessons - no_lessons`, `tensor_lessons - no_lessons`, and `tensor_lessons - text_lessons`. Keep source-attempt scores separate from retry denominators. Show wins, losses, ties, and infrastructure-invalid cases. Do not discard initial successes or model failures. Report all attempted cases, and use a clearly specified complete-pair denominator for paired comparisons.

Distinguish agent failure from unavailable infrastructure. Record cold/warm serving conditions. Do not infer speedups from token counts or the previous LongMemEval ingestion benchmark. A three-task smoke test demonstrates plumbing and produces illustrative results; it cannot establish statistical superiority or a general learning benefit.

## 9. Required tests and smoke acceptance

Write targeted behavioral tests for the adapter/orchestrator boundaries, with fake model and environment interfaces where appropriate:

1. The text arm receives the exact canonical lesson payload; the tensor arm and no-lesson arm do not receive it or the source transcript.
2. Writer ingestion starts empty, occurs once for the bundle, generates no assistant acknowledgement, exports a valid snapshot, and restores into a fresh session without transcript carryover.
3. Actor/judge/extractor sessions are independent. Evaluation actor calls never trigger native commits, and the tensor arm has reading enabled after restore.
4. Pending history cannot accidentally enter the master lesson snapshot through `save_state()`.
5. A reset occurs before every source/retry episode, and evaluation occurs before the next reset. Failure to reset blocks the paired run.
6. Native snapshot absence/identity mismatch, malformed judge/lesson output, task failures, and resume hash mismatches are explicit outcomes rather than silent fallbacks.
7. Task history is formatted exactly once per decision; action parsing and context limits are handled consistently.

Then run a **real** smoke test with the local MemT model and actual Shopping service. Mock-only tests are insufficient. Evidence must include successful lesson ingestion, independent snapshot restore, real browser actions in every condition, official evaluation attempts, and a consolidated report. Model failure to solve a task is a valid experimental outcome; do not keep tuning prompts until the tensor condition wins.

Audit both the immutable snapshot checksum and live evaluation behavior. An unchanged file alone does not prove the live session was read-only. Check native commit/request traces or state versions, and, where supported, use a safe read-only export of published state that does not commit actor history. Report the strength of the evidence actually available.

Run relevant existing regression tests if shared interfaces change. Follow repository restrictions on formatting/static-check tools. Do not initiate unrelated full-suite jobs or long GPU benchmarks. If the environment blocks live testing, finish what can be implemented and tested independently, then report the exact blocking prerequisite and the command to resume. Never label an unexecuted real smoke test as passed.

## 10. Future transfer boundary

No embedding-based retrieval is needed for this same-task phase: the lesson bundle is deliberately selected from that task's source experience. Save experience IDs and task-query provenance so transfer can later use ReasoningBank's retriever.

Later transfer must use separate source/evaluation task sets, freeze a bank, retrieve once per evaluation query, and share the selected experience IDs between text and tensor conditions. Do not implement or run that phase now. Do not claim that feeding a task its own lessons evaluates retrieval or generalization.

## 11. Report back and stop

When implementation and the bounded smoke test finish, report:

1. What was implemented, with actual file paths and the state of each repository/branch.
2. Exact setup and CLI commands to reproduce or resume; sanitized configuration examples.
3. Checkpoint, dataset, ReasoningBank, browser harness, evaluator, and service versions.
4. Targeted test results and real smoke status, clearly separated.
5. Per-task source and three-condition retry results, plus timing/token/state audits.
6. Confirmation of identical lesson content, reset isolation, no native writes during retries, and no cross-condition leakage, with artifact references.
7. All deviations from this prompt or upstream ReasoningBank, unsupported assumptions, and failures/blockers.
8. Local artifact/report locations and a suggested next bounded run. Do not launch the full Shopping benchmark or transfer study automatically.

Prioritize an interpretable comparison over a large run. The task is complete when the implementation and smoke evidence are reviewable, or when an external blocker has been precisely identified after all independent work is complete. Do not modify unrelated experiment results or claim improvement from an engineering smoke sample.
