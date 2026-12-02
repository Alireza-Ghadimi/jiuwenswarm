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

The cohort controller validates the smoke gate, freezes the catalog and rotates retry order. The bounded parallel runner assigns the retry sessions to separate storefront replicas. The browser observations use stable page identifiers, and each action is translated back to the live page. The ChatGPT-backed extractor uses the same lesson schema and native tensor serialization as the local extractor. A separate native writer and verifier can archive the source trajectory as an experience tensor.
