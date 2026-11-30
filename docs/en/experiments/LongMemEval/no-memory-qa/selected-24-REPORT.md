# LongMemEval Small no-memory baseline

24 questions answered and graded. Overall accuracy was **6/24 (25.00%)**.

| Metric | This run | Selected 24 |
|---|---:|---:|
| Overall | 6/24 (25.00%) | 6/24 (25.00%) |
| Answerable | 0/18 (0.00%) | 0/18 (0.00%) |
| Abstention | 6/6 (100.00%) | 6/6 (100.00%) |
| knowledge-update | 3/9 (33.33%) | 3/9 (33.33%) |
| multi-session | 2/8 (25.00%) | 2/8 (25.00%) |
| single-session-assistant | — | — |
| single-session-preference | — | — |
| single-session-user | 1/1 (100.00%) | 1/1 (100.00%) |
| temporal-reasoning | 0/6 (0.00%) | 0/6 (0.00%) |
| Mean accuracy over represented question types | 39.58% | 39.58% |

The selected set contains 6 abstention questions out of 24. The full release contains 30 out of 500. Abstention is a subset of the six question types, so the abstention row overlaps the type rows.

The reader was the local MemTensor/MemT-1.0-Nano server, invoked through JiuwenSwarmCodeAdapter and its OpenJiuwen DeepAgent. Each question had a unique conversation ID, zero tools, one user message, and the same system instruction. The runner checked the actual outgoing message list and the returned text on every turn. The question date, histories, previous answers, tensors, Hindsight banks and reference answers were withheld from the reader.

The fixed system instruction was “Answer the question accurately in one concise sentence.” Temperature was zero, thinking was disabled by the deployed server, and the output limit was 500 tokens. Responses ending at the token limit: 0.

Scoring used a separate stateless request to the same local model with the published LongMemEval task-specific grading prompts. The upstream reference judge is GPT-4o-2024-08-06. Scores here are local self-judgments and may differ under independent grading.

[Per-question answers, references and labels](selected-24-results.jsonl) · [Upstream-format predictions](selected-24-hypotheses.jsonl) · [Protocol](protocol.json) · [Original evaluator](https://github.com/xiaowu0162/LongMemEval/blob/9e0b455f4ef0e2ab8f2e582289761153549043fc/src/evaluation/evaluate_qa.py)
