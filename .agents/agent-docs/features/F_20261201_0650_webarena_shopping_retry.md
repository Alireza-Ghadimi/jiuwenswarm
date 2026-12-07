---
id: F_20261201_0650_webarena_shopping_retry
title: WebArena Shopping same-task retry adaptation
type: F
author: Alireza Ghadimi
author_email: arghadimi.bme@gmail.com
modules:
  - scripts/experiments/webarena_full_chains
  - scripts/experiments/webarena_parallel_chains
  - scripts/experiments/webarena_shopping_rsi
  - tests/unit_tests/experiments
  - scripts/experiments/webarena_shopping_queue
files:
  - scripts/experiments/webarena_full_chains/__init__.py
  - scripts/experiments/webarena_full_chains/capacity.py
  - scripts/experiments/webarena_full_chains/chain.py
  - scripts/experiments/webarena_full_chains/freeze.py
  - scripts/experiments/webarena_full_chains/completion.py
  - scripts/experiments/webarena_full_chains/protocol.py
  - scripts/experiments/webarena_full_chains/recovery.py
  - scripts/experiments/webarena_full_chains/provision.py
  - scripts/experiments/webarena_full_chains/run.py
  - scripts/experiments/webarena_full_chains/login.py
  - scripts/experiments/webarena_full_chains/store.py
  - scripts/experiments/webarena_full_chains/scoring.py
  - scripts/experiments/webarena_full_chains/watcher.py
  - scripts/experiments/webarena_full_chains/guest.sh
  - scripts/experiments/webarena_full_chains/lifecycle.sh
  - scripts/experiments/webarena_full_chains/webarena-full-watcher.service
  - scripts/experiments/webarena_full_chains/webarena-full.service
  - tests/unit_tests/experiments/conftest.py
  - tests/unit_tests/experiments/test_webarena_full_preparation.py
  - tests/unit_tests/experiments/test_webarena_full_chains.py
  - tests/unit_tests/experiments/test_webarena_full_watcher.py
  - scripts/experiments/webarena_parallel_chains/extractor_model.py
  - scripts/experiments/webarena_parallel_chains/verify.py
  - tests/unit_tests/experiments/test_webarena_extractor_model.py
  - scripts/experiments/webarena_parallel_chains/gpt_fuzzy.py
  - tests/unit_tests/experiments/test_webarena_gpt_fuzzy.py
  - scripts/experiments/webarena_parallel_chains/__main__.py
  - scripts/experiments/webarena_parallel_chains/proxy.py
  - scripts/experiments/webarena_parallel_chains/worker.py
  - tests/unit_tests/experiments/test_webarena_parallel_chains.py
  - docs/en/experiments/WebArenaShopping-RSI/README.md
  - scripts/experiments/webarena_shopping_rsi/artifacts.py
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

The cohort controller validates the smoke gate, freezes the catalog and rotates retry order. The bounded parallel runner assigns the retry sessions to separate storefront replicas. The browser observations use stable page identifiers, and each action is translated back to the live page. The ChatGPT-backed extractor uses the same lesson schema and native tensor serialization as the local extractor. A separate native writer and verifier can archive the source trajectory as an experience tensor.

The full controller runs ten independent chains per Shopping task. Within each chain a fresh source is followed by empty, text-lesson, lesson-tensor and experience-tensor retries. New source judgments, lesson extraction and the two independent task-completion graders use GPT-6.2-sol. Starting-input differences are recorded after the browser and account checks. Incomplete slots are retried with bounded backoff, preserving completed stages and frozen lessons. The local watcher reports validated chains by source judge.

## Full-run preparation and completion verification

A fresh run derives its 187 tasks from the pinned catalog and its ten replicas from the verified offline canonical storefront. Preparation checks every cloned disk and publishes the manifest and software release before a controller can start its guests. Preparation, freeze and execution require the source and all four distinct retry roles.

Completion checks the recorded stage inputs, every archived output, and each tensor against its source document. New slots freeze separate checksums for the five sets of metrics and GPT receipts. Controller recovery archives a stale final marker and reopens the affected slots. The local watcher counts validated slots regardless of the presence of a retry-policy sidecar. Its per-task report includes denominators for each of the six metrics and each of the six within-chain score comparisons.

The 74 experiment tests passed with temporary fixtures. They cover an interrupted disk copy and software release, invalid manifests, lost and modified files, reopening a final report, and task means with missing, blocked and zero results. A separate offline CLI check used a temporary real qcow2 snapshot, a fixture reset receipt, and the pinned catalog. Preparation and a second invocation both verified ten separate, byte-identical clones. No benchmark episodes ran.

The forward run adopted a separately frozen schedule amendment selecting slots 1–3. The scheduler assigns distinct physical replicas to up to two concurrent three-slot task groups. Rotation depends on the logical slot, so resuming on another replica preserves retry order. Final reconciliation and local reporting use the selected slots. The amendment retained four validated primary chains and the original stage identities. All 75 experiment tests passed, including six-lane dispatch and rotation independent of physical lane.
