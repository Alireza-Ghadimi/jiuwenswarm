# LongMemEval smoke test

The first session of test 42ec0761 passed ingestion in both stores. It contains 15 messages and 2,151 MemT input tokens. MemT restored the 41,944,024-byte frozen tensor in a fresh native session. Hindsight returned the exact source session and exported 19 memory units.

OpenJiuwen tensor and Hindsight bank: lme-smoke-small-42ec0761-0fb8a2dc
Frozen tensor: /home/alirezaghadimi/Documents/LongMemEval/selected-small-24/smoke/42ec0761/memt.safetensors
Text memory: /home/alirezaghadimi/Documents/LongMemEval/selected-small-24/smoke/42ec0761/hindsight.md
Source history: /home/alirezaghadimi/Documents/LongMemEval/selected-small-24/smoke/42ec0761/history.md
Tensor SHA-256: 9c95cab2aaafb47c12075db8401ca1b0c07550b00c2ad123c8d5ee04566ac5ae
Text SHA-256: 238a41f54d1eaa57829691e30abecb03af2c851ae5d309cec6e8e9e7fe4399a2

2026-11-21 04:31 UTC

Processing the selected 24 cases. The remaining 476 are queued.

Selected cases (24)
  MemT tensors saved and restored: 12/24
  Hindsight Markdown exports verified: 0/24
  Hindsight sessions submitted: 1,123/1,123
  Hindsight source sessions visible: 241/1,123
  Hindsight memory units visible: 2,751
  Failed or cancelled session submissions: 0
  Failed Hindsight operations: 0. Facts with failed consolidation: 0.
  Hindsight recovery attempts by the queue: 0

Remaining cases (476)
  MemT tensors saved and restored: 0/476
  Hindsight Markdown exports verified: 0/476
  Hindsight sessions submitted: 0/22,744
  Hindsight source sessions visible: 0/22,744
  Hindsight memory units visible: 0
  Failed or cancelled session submissions: 0
  Failed Hindsight operations: 0. Facts with failed consolidation: 0.
  Hindsight recovery attempts by the queue: 0

Smoke test: tensor verified, Hindsight text verified.
Worker status: MemT is working on or recovering its previous benchmark session. Its worker log records lease waits.

GB10 archive index: /home/alirezaghadimi/Documents/LongMemEval/full-small-500/README.md
Live job status: /home/alirezaghadimi/Documents/LongMemEval/STATUS.md
Selected cases: /home/alirezaghadimi/Documents/LongMemEval/selected-small-24/README.md
The GB10 sends a status email every two hours while the job runs.
