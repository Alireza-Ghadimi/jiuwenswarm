---
id: F_20261201_0650_webarena_shopping_retry
title: WebArena Shopping same-task retry adaptation
type: F
author: Alireza Ghadimi
author_email: arghadimi.bme@gmail.com
modules:
  - scripts/experiments/webarena_parallel_chains
  - scripts/experiments/webarena_shopping_rsi
  - tests/unit_tests/experiments
  - scripts/experiments/webarena_shopping_queue
files:
  - scripts/experiments/webarena_parallel_chains/extractor_model.py
  - scripts/experiments/webarena_parallel_chains/run-gb10.sh
  - scripts/experiments/webarena_parallel_chains/verify.py
  - tests/unit_tests/experiments/test_webarena_extractor_model.py
  - scripts/experiments/webarena_parallel_chains/gpt_fuzzy.py
  - tests/unit_tests/experiments/test_webarena_gpt_fuzzy.py
  - scripts/experiments/webarena_parallel_chains/__main__.py
  - scripts/experiments/webarena_parallel_chains/proxy.py
  - scripts/experiments/webarena_parallel_chains/worker.py
  - tests/unit_tests/experiments/test_webarena_parallel_chains.py
  - scripts/experiments/webarena_shopping_rsi/__main__.py
  - scripts/experiments/webarena_shopping_rsi/native.py
  - scripts/experiments/webarena_shopping_rsi/harness.py
  - scripts/experiments/webarena_shopping_rsi/repeatability.py
  - tests/unit_tests/experiments/test_webarena_repeatability.py
  - scripts/experiments/webarena_shopping_rsi/lessons.py
  - scripts/experiments/webarena_shopping_rsi/reset.py
  - scripts/experiments/webarena_shopping_rsi/report.py
  - tests/unit_tests/experiments/test_webarena_shopping_rsi.py
  - scripts/experiments/webarena_shopping_queue/__main__.py
  - scripts/experiments/webarena_shopping_queue/worker.py
  - scripts/experiments/webarena_shopping_queue/run.py
  - scripts/experiments/webarena_shopping_queue/mail.py
  - tests/unit_tests/experiments/test_webarena_shopping_queue.py
designs: []
design_note: The reviewed input for this task was the server implementation handoff under docs/en/experiments/WebArenaShopping-RSI.
---

# WebArena Shopping same-task retry adaptation

The experiment selects storefront-only tasks from the pinned ReasoningBank annotations. Four separate trajectories produce a source experience and three independent retries. Deployment uses the WebArena-Verified Magento application in an emulated x86-64 guest under the GB10 user's systemd manager. A QEMU snapshot captures both persistent data and running services. Restoring it supports paired comparisons on a single host. The reset check changes an authenticated Magento customer field and verifies restoration.

The CLI writes immutable receipts at the source, proxy judgment, extraction, encoding and retry boundaries. It uses the upstream GenericAgent parser with the checkpoint tokenizer and one stateless query per decision. Server worker transaction receipts and read-only exports provide live evidence about memory changes. Upstream fuzzy evaluation is unavailable when it requires a paid provider. Missing scores are excluded from their specific pair denominator.

The GB10 native verification used the real Nano checkpoint and independently restored an illustrative bundle. The empty inputs exported zero tensor keys and the restored reader retained its published tensor payload. Seventeen targeted tests passed including the pinned parser. The runbook and live results under the experiment output root provide reproduction and case-level evidence. See [the runbook](../../../docs/en/experiments/WebArenaShopping-RSI/README.md).

The full-cohort user service freezes a 187-task manifest after the smoke gate passes. It reuses three verified cases, rotates retries for the rest, verifies stage hashes on restart, archives interrupted attempts and sends milestone reports with Gmail receipts. The GB10 verified the authenticated Magento account mutation and snapshot rollback. Cold homepage setup for tasks 47 and 96 exceeded 90 seconds before inference. Recovery preserved both starts and extended initial navigation to seven minutes while keeping the same actor budget. All 12 smoke episodes completed, all three canonical lesson hashes matched their writer receipts, and every retry passed its live memory audit. Task 21 scored zero in every condition. Tasks 47 and 96 had unavailable official fuzzy scores. The only complete pair was a tie in each comparison. The full cohort started with the three verified smoke cases and began task 22. Gmail returned a receipt for the smoke report. The runner and supervisor passed 22 targeted tests.

The full queue was disabled at the user’s request after task 320, with 89 processed tasks. A separate ten-repeat no-lesson diagnostic used task 26, a prior discordant pair with a local official evaluator. Fresh native sessions, greedy decoding, Magento readiness checks, stable element labels and a first-input token check produced identical observation, input, output and action sequences across all ten trials. The two distinct raw starting trees yielded one model-visible input. All ten rewards were zero. An unescaped quote in the answer action exhausted both formatting repairs. Pre-inference readiness trials remain separately archived. All 25 targeted tests passed. The run report is in ~/Documents/WebArenaShopping-RSI/repeat-26-controlled/REPORT.md.

The repeatability CLI now inherits the cohort actor temperature by default and accepts a Shopping task ID. At the GB10 default of 0.7, task 26 scored 7/10 and the additional task 274 scored 8/10. Every repeat was scored and used the verified baseline and empty native memory. For each task the tokenized starting input matched across all ten repeats. Task 26 also matched the starting input in the prior greedy diagnostic. The historical greedy artifacts remain in their original directory.

The bounded task 24 and 274 study runs a fresh source for each repeat and releases three retry sessions concurrently after verifying their starting inputs. Snapshot copies passed a cross-replica customer mutation and rollback test. Each browser keeps the same canonical storefront origin while reaching its assigned replica. The report measures actual request overlap and paired source and retry agreement. All 28 targeted experiment tests passed.

All 20 chains finished on December 1. The final audit verified 80 browser episodes, 160 distinct native sessions and three overlapping retry requests in every chain. Task 274 scored 8/10 for the source, 10/10 without lessons, 9/10 with text and 8/10 with tensor lessons. Source and no-lesson retry agreed on eight pairs. All 40 task 24 episodes reached the unavailable official fuzzy-scoring path. Inspection of the saved answers found that 9 sources, 9 no-lesson retries, 8 text retries and 8 tensor retries said no reviewer had mentioned an unfair price. The remaining six transcripts ended with the default greeting. Those counts describe responses separately from official rewards. The original storefront was restored to its verified baseline. The detailed table and per-chain verification are in ~/Documents/WebArenaShopping-RSI/parallel-chains-24-274/RESULTS.md.

The post-run GPT fuzzy scorer reconstructed the actual BrowserGym evaluator inputs for task 24. A ChatGPT-authenticated GPT-6.2 Sol call graded 35 distinct answers against the pinned unachievable-reason reference in one treatment-blinded batch. Six no-answer episodes shared the BrowserGym fallback input. Source and no-lesson retry scored 9/10 each, with agreement in eight pairs. Text and tensor retries each scored 8/10. The scorer records its prompt, verdicts and per-episode mapping alongside the original experiment. The experiment suite passed 32 tests.

The stronger-extractor variant routes the existing lesson role through ChatGPT-authenticated GPT-6.2 Sol, retaining the MemT actor, proxy judge, upstream prompts, canonical serializer and format repair. Each new source also writes a separate verified native tensor from its full UTF-8 trajectory. Fresh writer and verifier sessions and document checksums distinguish the raw archive from the lesson tensor. Only the lesson tensor initializes the tensor retry. Task 189 was chosen after screening the 63 completed cases with four numeric scores in the overnight cohort. The archived task 189 scores were 0, 0, 1 and 1 in source, no-lesson, text and tensor order. Its local evaluator checks the latest pending order total. This is an outcome-selected pilot.

The end-to-end GPT pilot under ~/Documents/WebArenaShopping-RSI/gpt189-validation scored 1 for the source, 0 for the no-lesson retry and 1 for both lesson retries. The archived raw document comprised 18,565 MemT document tokens. The extracted lesson bundle comprised 266. Both restored successfully in separate verifier sessions, and the three retries overlapped for 5.67 seconds of native requests. The first launch hit the local unified-memory guard before the server returned any actor output. The validation run used lower replica memory limits and waited for native inference readiness. All 36 targeted tests passed.
