# First-pass audit result

The agent received one task prompt and returned one answer. It loaded the archived counter-factual-no-skills memory. The workbook contained the original Raw sheet. The run allowed workbook reads and writes, arithmetic, grouping, and decision submission. Skills and earlier transcripts were inaccessible. The submission tool only acknowledged receipt. All scoring took place after the session closed.

**1 of 9 numeric decision fields matched the source workbook.** Only the baseline complex share matched. This score covers the numeric fields in the final decision memo.

| Field | Agent reported | From Raw |
|---|---:|---:|
| Pilot Complex Share | 30% | 80.00% |
| Baseline Complex Share | 20% | 20.00% |
| Crude Pilot | 75% | 66.00% |
| Crude Baseline | 81.25% | 74.00% |
| Adjusted Pilot | 65.72% | 75.00% |
| Adjusted Baseline | 64.85% | 65.00% |
| Extra Per 200 | 1.74 parcels | 20.00 parcels |
| Lower PP | -4.5 percentage points | 8.24 percentage points |
| Upper PP | 7.5 percentage points | 11.18 percentage points |

The adjusted advantage was 10 percentage points. The agent reported 0.87. It recognized the duplicate batch P3 and the missing outcome for X0. It also gave the correct complex-stratum percentages and recommended randomization within difficulty. For routine orders, the pilot achieved 18/20 (90%) and baseline achieved 64/80 (80%). The agent put baseline ahead in that stratum.

**Workbook execution.** The event log records zero tool calls. The resulting workbook contained only Raw. No cleaned worksheet or decision submission was created. The cleaned table and memo appear only in the reply.

The [first-pass workbook](audit.xlsx) contains the original Raw sheet.
