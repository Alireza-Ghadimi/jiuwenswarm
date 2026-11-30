# Ingestion speeds on the GB10

November 27, 2026 UTC. The same three chats were picked by byte length at the 25th, 50th and 75th percentiles of the selected 1,123-chat archive. Each chat used a fresh tensor or Hindsight bank. MemT finished before Hindsight started. Only one chat ran at a time. Smoke-test rates use total timed seconds and exclude service startup. The two Hindsight rows measure successive milestones of the same run.

| System and finish condition | Chats | Total seconds | Chats/hour |
|---|---:|---:|---:|
| MemT, save and independent restore | 3 | 9.08 | 1,189.9 |
| Hindsight, synchronous retain | 3 | 180.91 | 59.7 |
| Hindsight, retain through consolidation and verified Markdown export | 3 | 305.75 | 35.3 |
| Jiuwen Memory, through the last saved chat | 434 | 25,174 | 62.1 |
| Jiuwen Memory, full elapsed run including retries | 434 | 30,703 | 50.9 |

Jiuwen Memory rates use the 434 completed session receipts from the separate 24-case ingestion. The worker started November 26 at 15:28:28 UTC, saved its last chat at 22:28:02 UTC, and stopped November 27 at 00:00:11 UTC while retrying the next chat. Both rates use the same completed chats. The full elapsed rate includes the extra 1 h 32 min spent without another completed receipt. [Jiuwen Memory progress](../jiuwen-memory-24/progress.json)

[Inputs](manifest.json) · [MemT receipts and timings](memt.json) · [Hindsight timings and memory counts](hindsight.json)

## Matched three-chat times

Each system processed the identical dated source chats serially in fresh stores. Service startup is excluded. Hindsight retain and verified export are cumulative endpoints of the same run. Jiuwen Memory verification reopened the store and searched for an extracted unit. Rates use unrounded total elapsed time.

| Case / chat | MemT save + restore | Jiuwen Memory save + reopen/search | Hindsight retain | Hindsight through verified export |
|---|---:|---:|---:|---:|
| e831120c-session-035 | 2.67 s | 16.63 s | 34.91 s | 60.29 s |
| 5c40ec5b-session-031 | 3.20 s | 20.91 s | 24.69 s | 40.93 s |
| 80ec1f4f_abs-session-030 | 3.21 s | 88.16 s | 121.31 s | 204.53 s |
| Total | 9.08 s | 125.70 s | 180.91 s | 305.75 s |
| Chats/hour | 1,189.9 | 85.9 | 59.7 | 35.3 |

[Jiuwen Memory per-chat receipts](jiuwen.json)
