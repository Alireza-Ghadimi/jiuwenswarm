# LongMemEval Small on the GB10

This directory contains the ingestion and evaluation programs, reports, and per-case results for MemT, Hindsight, and Jiuwen Memory. Session numbers refer to chats within a case.

| Experiment | Results |
|---|---|
| Memory methods on the selected 24 questions | [Answer accuracy and model responses](selected-24-qa/routed-mem-t/ten-control/qa-hindsight/REPORT.md) |
| Manually routed MemT on the same 24 questions | [Accuracy, evidence, and judge correction](selected-24-qa/manual-routing/REPORT.md) |
| MemT-10CRD routing across 500 cases | [Target ranks](full-500-10crd/REPORT.md) and [CSV](full-500-10crd/case-ranks.csv) |
| Jiuwen Memory on the selected 24 | [Protocol](jiuwen-memory-24/README.md) and [answers](jiuwen-memory-24/answers.jsonl) |
| Serial ingestion on matched chats | [Measured time and throughput](serial-smoke-20261127/REPORT.md) |
| Development of MemT-10CRD-2 | [Experiment report (PDF)](reports/From-MemT-to-MemT-10CRD-2.pdf) |

The GB10 working archive is at `~/Documents/LongMemEval`. The services and scripts use the existing model and runtime at `~/.cache/mem-jiuwen`, the JiuwenSwarm checkout at `~/Mem-Jiuwen`, and the cleaned Small dataset revision recorded in [the benchmark protocol](no-memory-qa/protocol.json). Raw histories, frozen tensors, local databases, operational logs, and mail receipts live on the GB10. References to those files in the experiment reports resolve within that archive. The Jiuwen Memory dependency revision is recorded in its protocol. The selected case IDs are in the repository's `test-id.md`.
