# LongMemEval Small — 24 selected histories

This archive follows the order in [test-id.md](/home/alirezaghadimi/Mem-Jiuwen/test-id.md). Each case has its own MemT tensor and Hindsight bank. Both consume every dated text message in the published order, including assistant-first sessions and distractors. Evaluation questions, answers, evidence flags, and answer-session IDs are excluded. No benchmark score is implied.

The input is the [cleaned Small release](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/blob/98d7416c24c778c2fee6e6f3006e7a073259d48f/longmemeval_s_cleaned.json). [Manifest](manifest.json) records the revision, corpus checksum, source session IDs, dates, message counts, and hashes of the precise bytes fed to both systems. Dates have no published time zone. Hindsight receives them as UTC without shifting the wall clock.

## Files and restoration

Each test directory contains `history.md`. A published `memt.json` verifies the frozen `memt.safetensors` and the independently writable TUI copy. `operations.json` records Hindsight ingestion jobs. A published `hindsight.json` verifies every stored source document and the extracted memory exported to `hindsight.md`. Refer to [live progress](PROGRESS.md) for completion.

On the GB10, start OpenJiuwen with `~/Mem-Jiuwen/run-memt-gb10-tui.sh --hindsight`. Use `/memt use HANDLE` to select a live tensor or `/hindsight use HANDLE` to select the matching bank. Hindsight reads use `/hindsight recall QUESTION` or `/hindsight reflect QUESTION`. Keep the archived tensor for restoring a clean copy after a native chat updates its live tensor.

| Test ID | Sessions | Messages | TUI tensor / Hindsight bank |
|---|---:|---:|---|
| [42ec0761](42ec0761/history.md) | 48 | 521 | `lme-s-42ec0761-3c1fb118` |
| [f685340e](f685340e/history.md) | 41 | 424 | `lme-s-f685340e-6e6ecab8` |
| [7401057b](7401057b/history.md) | 47 | 446 | `lme-s-7401057b-f55ded2e` |
| [6a1eabeb](6a1eabeb/history.md) | 40 | 413 | `lme-s-6a1eabeb-099e44d6` |
| [5c40ec5b](5c40ec5b/history.md) | 51 | 479 | `lme-s-5c40ec5b-5b69f7a0` |
| [0977f2af](0977f2af/history.md) | 44 | 484 | `lme-s-0977f2af-f9149bea` |
| [gpt4_5438fa52](gpt4_5438fa52/history.md) | 50 | 513 | `lme-s-gpt4_5438fa52-cb51f2fd` |
| [gpt4_fa19884d](gpt4_fa19884d/history.md) | 50 | 556 | `lme-s-gpt4_fa19884d-d842afb4` |
| [0db4c65d](0db4c65d/history.md) | 44 | 462 | `lme-s-0db4c65d-4cfca01f` |
| [gpt4_6dc9b45b](gpt4_6dc9b45b/history.md) | 48 | 565 | `lme-s-gpt4_6dc9b45b-3558e6cc` |
| [gpt4_fe651585](gpt4_fe651585/history.md) | 48 | 471 | `lme-s-gpt4_fe651585-9704c41f` |
| [gpt4_1d80365e](gpt4_1d80365e/history.md) | 51 | 517 | `lme-s-gpt4_1d80365e-90d8e764` |
| [a3332713](a3332713/history.md) | 42 | 467 | `lme-s-a3332713-d15cea43` |
| [27016adc](27016adc/history.md) | 45 | 491 | `lme-s-27016adc-249ed345` |
| [e3038f8c](e3038f8c/history.md) | 45 | 458 | `lme-s-e3038f8c-e077c88d` |
| [720133ac](720133ac/history.md) | 47 | 466 | `lme-s-720133ac-84ba2813` |
| [157a136e](157a136e/history.md) | 47 | 503 | `lme-s-157a136e-6e0cfb02` |
| [e831120c](e831120c/history.md) | 47 | 481 | `lme-s-e831120c-e44081f0` |
| [bc8a6e93_abs](bc8a6e93_abs/history.md) | 47 | 493 | `lme-s-bc8a6e93_abs-4570ecc7` |
| [80ec1f4f_abs](80ec1f4f_abs/history.md) | 44 | 479 | `lme-s-80ec1f4f_abs-cfced522` |
| [2698e78f_abs](2698e78f_abs/history.md) | 46 | 462 | `lme-s-2698e78f_abs-d6f47c90` |
| [6aeb4375_abs](6aeb4375_abs/history.md) | 46 | 521 | `lme-s-6aeb4375_abs-c3dcff0e` |
| [a96c20ee_abs](a96c20ee_abs/history.md) | 53 | 535 | `lme-s-a96c20ee_abs-f9cc1b45` |
| [031748ae_abs](031748ae_abs/history.md) | 52 | 523 | `lme-s-031748ae_abs-0edc5cd5` |

**Total** — 24 cases, 1,123 sessions, 11,730 messages.
