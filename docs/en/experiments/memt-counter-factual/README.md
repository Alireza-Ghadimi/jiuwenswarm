# Can MemT repeat a parcel-routing audit from saved memory?

**OpenJiuwen · MemT-1.0-Nano · 19 November 2026**

Two guided runs completed the audit and produced a verified decision. In the third run, the agent loaded the latest saved memory and received the full task in one prompt. It made **zero tool calls** and got **1 of 9 numeric decision fields** right. Its largest error changed the decision: it reported that missing outcomes could erase the pilot’s advantage. The workbook showed that the advantage stayed positive across all possible outcomes for those orders.

## The three runs

Each run used the same fictional parcel-routing data. The task was to clean the workbook, compare on-time delivery rates at a common mix of routine and complex orders, and assess how missing outcomes could change the result.

| OpenJiuwen chat | Starting memory and skill access | User turns | Tool calls | Outcome |
|---|---|---:|---:|---|
| `counter-factual` | Fresh memory. Agent loaded the `data-analysis` skill. | 9 | 17 | Wrote the clean sheet and published the verified decision after corrections. |
| `counter-factual-no-skills` | Restored the first run’s tensor. Skills and the earlier transcript were blocked. | 5 | 11 | Reproduced the clean sheet and verified decision. Needed feedback on the source data, missing-outcome calculation, and final units. |
| `counter-factual-no-skill-2` | Restored the second run’s tensor. Skills and earlier transcripts were blocked. | 1 | 0 | Described a clean sheet in its reply. The workbook still contained only `Raw`, and no decision was submitted. |

The third run had tools for reading, writing, grouping, calculating, and submitting a decision. It received no follow-up prompt or grading feedback. The figures below were checked against the raw workbook after the turn ended.

## First-pass scorecard

| Numeric field in the agent’s memo | Agent reported | Verified from workbook |
|---|---:|---:|
| Pilot orders that were complex | 30% | 80% |
| Baseline orders that were complex | **20%** | **20%** |
| Pilot on-time rate, observed mix | 75% | 66% |
| Baseline on-time rate, observed mix | 81.25% | 74% |
| Pilot on-time rate, 50:50 mix | 65.72% | 75% |
| Baseline on-time rate, 50:50 mix | 64.85% | 65% |
| Additional on-time deliveries per 200 at the 50:50 mix | 1.74 | 20 |
| Pilot advantage if all five missing outcomes were late | −4.50 percentage points | +8.24 percentage points |
| Pilot advantage if all five missing outcomes were on time | +7.50 percentage points | +11.18 percentage points |

The baseline group’s complex share was the sole match among these nine fields. Elsewhere in the reply, the agent correctly identified duplicate batch `P3`, the missing outcome for batch `X0`, and both complex-order on-time rates. It also recommended randomizing a follow-up within each difficulty level.

## Why the error mattered

The eight complete batches contained 100 pilot orders and 100 baseline orders. For routine orders, the pilot delivered **18/20** on time (90%) and baseline delivered **64/80** (80%). For complex orders, the figures were **48/80** (60%) and **10/20** (50%). The pilot led within both groups but handled many more complex orders. That explains how it could trail by **8 percentage points** overall and lead by **10 percentage points** at an equal mix.

The first-pass memo estimated the equal-mix advantage at **0.87 percentage points**. It also used the wrong case mix when analyzing the five orders with unknown outcomes. Using the source counts, the pilot’s adjusted advantage ranges from **+8.24 to +11.18 percentage points**. Those bounds cover the five missing outcomes only. Sampling uncertainty and other differences between the observational groups remain.

## What the memory test established

In a separate read-only check, a fresh session loaded the second run’s tensor and recalled the adjusted advantage and its units without the workbook or transcript. It misremembered the reason for the last correction. In the subsequent first-pass audit, restoring that tensor did not ensure that the agent would inspect the data or produce a reliable decision. There was one attempt per condition, and the runs differed in starting memory, skill access, and operator feedback. The experiment therefore leaves the individual effect of each factor unresolved.

## Run artifacts

| Chat | Workbook | Result |
|---|---|---|
| `counter-factual` | [Workbook](counter-factual/audit.xlsx) | [Final decision](counter-factual/decision.md) |
| `counter-factual-no-skills` | [Workbook](counter-factual-no-skills/audit.xlsx) | [Final decision](counter-factual-no-skills/decision.md) |
| `counter-factual-no-skill-2` | [Workbook](counter-factual-no-skill-2/audit.xlsx) | [First-pass scorecard](counter-factual-no-skill-2/first-pass-results.md) |
