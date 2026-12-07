# WebArena Shopping at 5, 10 and 30 browser steps

110 verified new replays, one fresh run for each actor, source and condition. Each reported cell represents the same 11 saved sources across five tasks. Five- and ten-step scores are the saved historical observations. The earlier study recorded ten steps for two conditions. The other three have no historical ten-step score.

## Mean GPT partial score

| Judge / extractor | MemT 5 | MemT 10 | MemT 30 | Luna 5 | Luna 10 | Luna 30 |
|---|---:|---:|---:|---:|---:|---:|
| No lessons | 0.670 | 0.670 | 0.648 | 0.852 | 0.852 | 0.705 |
| Current / current | 0.136 | 0.318 | 0.409 | 0.614 | 0.659 | 0.648 |
| Current / upstream | 0.182 | — | 0.295 | 0.375 | — | 0.705 |
| Upstream / current | 0.364 | — | 0.477 | 0.375 | — | 0.523 |
| Upstream / upstream | 0.182 | — | 0.511 | 0.523 | — | 0.716 |

## GPT binary passes out of 11

| Judge / extractor | MemT 5 | MemT 10 | MemT 30 | Luna 5 | Luna 10 | Luna 30 |
|---|---:|---:|---:|---:|---:|---:|
| No lessons | 7 | 7 | 5 | 4 | 4 | 6 |
| Current / current | 1 | 3 | 4 | 6 | 6 | 7 |
| Current / upstream | 1 | — | 3 | 4 | — | 6 |
| Upstream / current | 4 | — | 5 | 4 | — | 5 |
| Upstream / upstream | 2 | — | 5 | 3 | — | 7 |

## Answers submitted out of 11

| Judge / extractor | MemT 5 | MemT 10 | MemT 30 | Luna 5 | Luna 10 | Luna 30 |
|---|---:|---:|---:|---:|---:|---:|
| No lessons | 11 | 11 | 10 | 11 | 11 | 11 |
| Current / current | 6 | 9 | 9 | 8 | 10 | 11 |
| Current / upstream | 6 | — | 10 | 7 | — | 11 |
| Upstream / current | 5 | — | 10 | 8 | — | 11 |
| Upstream / upstream | 5 | — | 11 | 8 | — | 11 |

## Mean executed browser steps

| Judge / extractor | MemT 5 | MemT 10 | MemT 30 | Luna 5 | Luna 10 | Luna 30 |
|---|---:|---:|---:|---:|---:|---:|
| No lessons | 3.000 | 3.000 | 2.545 | 2.000 | 2.000 | 2.091 |
| Current / current | 4.545 | 6.000 | 11.636 | 4.455 | 5.636 | 4.455 |
| Current / upstream | 4.364 | — | 4.818 | 4.091 | — | 3.818 |
| Upstream / current | 4.455 | — | 8.636 | 4.182 | — | 5.182 |
| Upstream / upstream | 4.364 | — | 10.727 | 4.000 | — | 4.182 |

New replays can diverge before step five. Differences across caps include run-to-run variation. Frozen lesson bytes, starting storefront identity and GPT-6.2-sol grader receipts were verified. Luna used provider-managed sampling through ChatGPT. The selected sources come from previous MemT judgment disagreements.

## Replay timing

Mean seconds per completed replay, over 55 replays per actor. The complete study took 5 h 23 min of wall time with up to six concurrent storefronts.

| Stage | MemT | GPT-6-luna |
|---|---:|---:|
| Restore storefront VM | 23.7 | 23.0 |
| Browser startup to first decision, excluding observation capture | 275.9 | 258.4 |
| Observation capture and page stabilization across the episode | 109.6 | 74.7 |
| Actor response time across all calls | 23.7 | 23.9 |
| Remaining browser actions and harness work | 103.4 | 60.9 |
| Total before grading | 536.2 | 440.8 |
| Additional elapsed time through grading, including waits and retries | 8.9 | 117.9 |

Startup and remaining browser work are derived from episode timestamps. These intervals include both harness and storefront work. The actor response times include transport. MemT made 435 calls and Luna made 225.

[Paired replay scores](paired-results.csv)
