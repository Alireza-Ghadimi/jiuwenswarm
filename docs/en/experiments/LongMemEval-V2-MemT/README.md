# LongMemEval-V2 on the OpenJiuwen GB10

## OpenJiuwen TUI with MemT

Use `tui_small.py` for the deployed product. It opens the real OpenJiuwen terminal UI, waits for a registered gateway session, and submits both the history and the questions through its normal MemT chat route. The GB10 MemT service stays running between sessions. The older `small.py answer` and `probe.py` call the model or helper directly and belong to the native-client comparison below.

Small has separate ordered histories of 100 trajectories for web and enterprise. The TUI ingests each text record as an ordinary turn with an acknowledgement. Long records are split at UTF-8 boundaries. A new writer session resumes from the previous trajectory’s tensor. The runner verifies the TUI’s save receipts and compares the exported user turns against the input before publishing a checkpoint. Each question goes into its own fresh TUI with a disposable copy of the frozen tensor or with empty memory. The installed TUI uses its deployed generation settings. No earlier questions, answers, grades, or chat transcripts are passed to the reader. [Dataset and schema](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/blob/f152293e235517d504809563c833d7190b8c713b/SCHEMA.md)

The default run covers the 422 text questions. Local grading covers 294 of those. The remaining 128 text answers require a judge, and the 29 image questions require an image-capable path. This experiment evaluates answers from the deployed app. The upstream leaderboard measures a retrieved-evidence pipeline with a fixed reader. [Official benchmark](https://github.com/xiaowu0162/LongMemEval-V2)

The input manifests have already been prepared on this host. For a complete integrated text run, use the system Python for the terminal driver and the benchmark environment for grading. The integrated results live under `~/.cache/mem-jiuwen/benchmarks/lme-v2-openjiuwen-tui-small-v1/`. Builds and answer files resume at the last verified trajectory or question.

```bash
cd ~/Documents/LongMemEval-V2-MemT
set -e
py="$HOME/.cache/mem-jiuwen/memt-venv/bin/python"
runs="$HOME/.cache/mem-jiuwen/benchmarks/lme-v2-openjiuwen-tui-small-v1"
for domain in web enterprise; do
  python3 tui_small.py build "$domain"
  for arm in empty memory; do
    python3 tui_small.py answer "$domain" "$arm"
    "$py" small.py score "$domain" "$arm" --answer-file "$runs/$domain/full/answers-$arm.json"
  done
done
```

A short pilot uses `build web --stop-after 1` and `answer web ARM --pilot-prefix 1 --limit 1` with the same runner. Its results go in `web/pilot-001/` and have a shorter history than benchmark Small. A separate recall diagnostic replays six recorded states from a public enterprise trajectory and asks a question with a known answer in two fresh chats. Reproduce it with `python3 tui_probe.py NEW_OUTPUT_DIRECTORY`.

### Verified on the GB10

| Test through OpenJiuwen | Empty memory | Frozen MemT tensor |
|---|---|---|
| Exact protocol title from the enterprise trajectory prefix | `UNKNOWN` | `Work Assignment: Assign Incidents to Relevant Agents` (exact) |
| Released web question `00aa905a`, with the first Small web trajectory as history | Unknown, 0/1 | Unknown, 0/1 |

The enterprise check sent 100,075 characters over seven TUI history turns. Each reader’s exported chat contains a single user question, and the source tensor’s SHA-256 stayed unchanged after both reads. [Integrated recall results](tui-recall/result.json) · [Restored chat](tui-recall/memt.txt) · [Empty chat](tui-recall/empty.txt)

The first web trajectory covered the Magento admin interface. The released question asked about the textbox on a custom forum homepage. The local benchmark grader scored both answers as incorrect. Only one of the 100 required web trajectories was available in this pilot. The integrated full-tier score remains unmeasured. [Web writer checkpoint](/home/alirezaghadimi/.cache/mem-jiuwen/benchmarks/lme-v2-openjiuwen-tui-small-v1/web/build.json) · [Restored web answer](/home/alirezaghadimi/.cache/mem-jiuwen/benchmarks/lme-v2-openjiuwen-tui-small-v1/web/pilot-001/answers-memory.json)

### Using both memory systems

The local TUI now supports Hindsight alongside MemT. Open a writer with `./run-memt-gb10-tui.sh --hindsight --session NAME`, then enter `/hindsight mirror BANK`. Each successful native turn updates the selected tensor and retains the user/assistant pair in that bank. In a new chat, select `/hindsight use BANK` and use `/hindsight recall QUESTION` for facts or `/hindsight reflect QUESTION` for an answer. Ordinary text in MemT mode uses its tensor. Hindsight queries leave both stores unchanged. The existing `tui_small.py` runner still measures only the tensor and empty controls. A full benchmark that also scores Hindsight needs a separate Hindsight reader and an uncontaminated domain bank. OpenJiuwen’s original built-in memory remains a third system. [Local TUI guide](/home/alirezaghadimi/Mem-Jiuwen/docs/en/Quickstart_tui.md)

## Earlier native-client preflight

The GB10 server advertises 2,048-token memory-write chunks and a 30,720-token maximum prefill. Native `ingest(document)` divides the text into writes internally. The model can therefore digest a history longer than its single prompt window. A completed history can be saved, its writer closed, and the snapshot restored later. [Local MemT inference guide](/home/alirezaghadimi/Mem-Jiuwen/memt-1.0/inference/README.md)

In a live engineering probe, the first six recorded states of a public enterprise trajectory produced 34,129 MemT document tokens. Ingestion took 11.55 seconds. The resulting snapshot was 41,944,024 bytes. A fresh session received a 45-token query about the protocol in the task goal. The reference title was “Work Assignment: Assign Incidents to Relevant Agents.” The empty-memory session answered `UNKNOWN`. With the tensor restored, the native client recovered the title. The existing OpenJiuwen TUI helper, given a disposable copy of the same tensor, changed “Work Assignment” to “Assign Work.” The frozen tensor’s checksum stayed the same. This used a diagnostic question written for the probe and did not contribute to benchmark accuracy. [Probe output](probe-result.json)

## Two experiments answer different questions

| Experiment | How an answer is produced | Appropriate comparison |
|---|---|---|
| **Direct native MemT client**, implemented here | Use the same local MemT server, tokenizer and native memory client as the TUI. MemT reads the tensor and directly answers. The batch runner bypasses terminal rendering. | Compare the same model and prompt with restored versus empty memory, using paired questions. |
| **Official memory-backend evaluation**, proposed | Register an upstream `Memory` subclass. Implement `insert(trajectory)` with MemT ingestion; implement `query(question, query_image)` by eliciting compact evidence from the frozen tensor. Return that evidence as the harness’s text context items. The benchmark reader answers the original question with the supplied evidence and question image where applicable. | Run upstream `no_retrieval` and MemT evidence with the fixed Qwen3.5-9B reader, identical prompts and scoring. The public leaderboard checks for GPT-5.2 as judge and combines accuracy with memory-query latency. |

The second route requires an adapter, reader endpoint, and access to the judge. The earlier `small.py answer` runner implements the direct native-client route. The upstream interface accepts text or file-backed image evidence. It cannot pass an opaque MemT tensor into the fixed reader. Include the time MemT spends restoring memory and generating evidence in the official retrieval latency. [Backend contract](https://github.com/xiaowu0162/LongMemEval-V2/blob/2cc8c540bdb87fe6761629b585e727e1c4704520/memory_modules/memory.py) · [Scoring and submission requirements](https://github.com/xiaowu0162/LongMemEval-V2/blob/2cc8c540bdb87fe6761629b585e727e1c4704520/leaderboard/README.md)

## Inputs, isolation, and scoring

- The checked-out harness revision is `2cc8c540bdb87fe6761629b585e727e1c4704520`. The text corpus, questions, and tier maps were downloaded from dataset revision `f152293e235517d504809563c833d7190b8c713b`. The core Small inputs were verified against the release checksums. The corpus contains recorded web and enterprise agent trajectories. No live websites or recorded actions are executed. [Data release](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/tree/f152293e235517d504809563c833d7190b8c713b)
- The builder reads only its ordered trajectory IDs and corpus records. Each complete document contains the trajectory identifier, domain, environment, goal, starting URL, ordered observations (including accessibility trees), recorded actions and thoughts, and the recorded task outcome. A task outcome is part of the released historical experience. Gold evaluation answers, question text, question types, and grading functions never enter a snapshot.
- The answer stage receives only question text as model input alongside the fixed system prompt. Each question starts a new native session. `enable_memory=False` disables learning from that question while a restored tensor remains readable. Both arms use temperature zero, thinking disabled, and a 512-token answer cap. The script records completion status, prompt tokens, session setup and restore time, and generation time. Ordinary TUI chat saves after every turn, which would let earlier test questions influence later ones if they shared a writable snapshot.
- The native run uses text observations from the histories. It omits historical screenshot pixels and excludes questions that explicitly require a screenshot. Of 451 questions, 422 are text-input questions. Among these, 294 can be graded locally with the pinned benchmark’s deterministic graders and 128 require a model judge. The local score reports correct and graded counts, coverage, and results by question type. It marks incomplete generations as failures. The 29 image questions and the outstanding judge decisions must remain visible when reporting coverage. [Benchmark scorer](https://github.com/xiaowu0162/LongMemEval-V2/blob/2cc8c540bdb87fe6761629b585e727e1c4704520/evaluation/qa_eval_metrics.py)

| Small coverage | All questions | Text with local grading | Text requiring judge | Question image |
|---|---:|---:|---:|---:|
| Web | 240 | 153 | 72 | 15 |
| Enterprise | 211 | 141 | 56 | 14 |
| **Total** | **451** | **294** | **128** | **29** |

Medium has **447 distinct ordered histories for 451 questions**, ranging from 387 to 500 trajectories in the pinned mapping. Reuse is valid only when the complete ordered history, preprocessing and model match. Reusing one snapshot per domain on Medium would expose questions to the wrong experience. [Released tier maps](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2/tree/f152293e235517d504809563c833d7190b8c713b/haystacks)

## Reproduce the standalone native-client comparison

The exact Small histories contain **31,432,048 web tokens** and **34,151,010 enterprise tokens** after applying this runner’s text serialization and the GB10 checkpoint’s tokenizer. At the 2,823–2,955 tokens/second observed in the preflight measurements, 65.58 million tokens would take roughly **6–7 hours for ingestion alone**. This extrapolates from short runs. Large-trajectory overhead, checkpointing, concurrent users and question answering can increase elapsed time. [Token inventory](small-inventory.json)

The preflight prepared both domain manifests, ingested the first web trajectory, closed the session, resumed, and checkpointed the second web trajectory. One released web question also exercised the empty-memory answer and offline scorer. No full-tier accuracy was measured. The full web build will resume at trajectory 3.

The BF16 model is already served at `127.0.0.1:30000`. The local runner, release data, and Python dependencies are in place. The following command runs one operation at a time on the shared GB10. Builds resume from the latest published checkpoint, and each question’s completed attempt is recorded before moving on.

```bash
cd ~/Documents/LongMemEval-V2-MemT
py="$HOME/.cache/mem-jiuwen/memt-venv/bin/python"
set -e
"$py" small.py prepare
for domain in web enterprise; do
  "$py" small.py build "$domain"
  for arm in empty memory; do
    "$py" small.py answer "$domain" "$arm"
    "$py" small.py score "$domain" "$arm"
  done
done
```

Once a domain’s complete tensor is available, `answer web memory --limit 10` and `answer web empty --limit 10` select the same first ten eligible web questions. A later invocation without a limit continues from the saved answers. For comparing arms, use the same IDs and report per-domain counts and the change in accuracy. At full local coverage the pooled denominator is 294. Keep build time, restoration and answer latency separate.

Prepared data and the pinned upstream checkout live in `~/.cache/mem-jiuwen/benchmarks/`. Run manifests, per-question answers and timing records live under `lme-v2-native-small-v1/{web,enterprise}/` there. Their `build.json` files identify the latest snapshots under `~/.cache/mem-jiuwen/state/`. These benchmark snapshots have their own names. The run uses neither personal TUI memories nor chat transcripts. To repeat the diagnostic separately, run `"$py" probe.py --output another-probe.json`.
