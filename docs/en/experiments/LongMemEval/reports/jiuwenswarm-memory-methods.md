# How JiuwenSwarm used Hindsight and MemT in LongMemEval

GB10 · November 23, 2026 · 24 selected cases from LongMemEval Small

**Each benchmark case had one cumulative MemT tensor and one Hindsight bank.** A case contained one evaluation question and 40–53 historical chat sessions. Across the 24 cases, both systems digested the same 1,123 sessions and 11,730 messages. Each writer received the dated conversations with the user and assistant roles preserved. The evaluation questions and reference answers were held out during ingestion.

| | Hindsight | MemT tensor |
|---|---|---|
| Local API used to write memory | Hindsight service on port 8890 | Native MemT service on port 30000 |
| What accumulated across a case’s chats | Source documents, extracted facts and consolidated observations in the case’s bank | A numerical memory state updated after each document in the same MemT session |
| What JiuwenSwarm used when asking a question | Relevant entries retrieved from the bank and inserted as text in the user message | The case’s saved state, loaded into the MemT session before generation |

## How the histories were saved

**Hindsight.** The writer submitted one complete historical chat per call to `POST /v1/default/banks/{bank_id}/memories` using `aretain_batch(..., retain_async=True)`. Each submission carried a document ID and the original session timestamp. Hindsight used the local MemT-Nano model to extract memories, indexed them, and consolidated observations. Once processing finished, the writer checked the source documents and exported the bank’s memory entries to `hindsight.md`. The 24 banks contained 20,803 exported entries. [Ingestion script](../selected-small-24/ingest.py)

**MemT.** A separate writer opened a fresh native MemT session for each case. It called `writer.ingest(document)` once per historical chat in dataset order. Every call updated that case’s running memory. After the final chat, `writer.save_state(...)` produced a single `memt.safetensors` file. The writer loaded it in another session to verify it, then archived it with a SHA-256 checksum. Hindsight and the tensor writer shared an underlying model server, but the tensor was built directly from the original chats through its own API calls. [Saved memories by case](../selected-small-24/README.md)

## What the agent received

For **Hindsight only**, the benchmark called `provider.prefetch(question)` before invoking JiuwenSwarm. The provider issued a recall request against that question’s bank, with a medium search budget, a configured 4,096-token recall budget, and source chunks disabled. It formatted the returned entries as bullets. The benchmark sent those bullets, a blank line, and the original question as one user message to the agent. The model generated the answer after retrieval. The Markdown export served as an audit copy. [Recall code](../selected-24-qa/recall.py) · [Prompt construction](../selected-24-qa/compare.py)

For **tensor only**, the benchmark used the question ID to select the saved tensor, verified its checksum, and loaded a copy with `session.load_state(...)` in a fresh native MemT session. JiuwenSwarm’s question was then sent to that session with tensor reads enabled and writes disabled. The tensor influenced generation inside the model. For **both memories**, the same native session setup received the exact Hindsight bullets and question used in the Hindsight-only run. For **no memory**, the reader received the question in a fresh stateless request. [Native reader](../selected-24-qa/native_reader.py)

## Worked example — the spare screwdriver

Case `42ec0761` asked “Do I have a spare screwdriver for opening up my laptop?” Its 48 chats contained 521 messages. They produced one roughly 40 MiB tensor and one Hindsight bank with 971 entries. Hindsight returned 108 entries for this question. The first said the user had found a spare screwdriver while organizing their computer desk and planned to use it to clean the laptop fans.

With those entries in the prompt, the agent answered yes and mentioned the desk and fans. With only the verified tensor loaded, it said it could not confirm whether the user had a spare screwdriver. [Tensor receipt](../selected-small-24/42ec0761/memt.json) · [Retrieved entries](../selected-24-qa/recall/42ec0761.json) · [Hindsight-only answer](../selected-24-qa/hindsight/turns/42ec0761.json) · [Tensor-only answer](../selected-24-qa/tensor/turns/42ec0761.json)

## What the comparison showed

| Memory available | Original question | With an explicit memory instruction and the question date |
|---|---:|---:|
| MemT tensor only | 6/24 | 8/24 |
| Hindsight only | 19/24 | 18/24 |
| Both | 12/24 | 12/24 |
| No memory | 6/24 | 6/24 |

The local MemT judge used LongMemEval’s grading rubric. In the dated run, the tensor alone earned credit on 7 of 18 answerable questions, compared with zero for no memory. Adding the tensor to Hindsight cost six points overall. Five of those came from questions where the history lacked the requested information. A read-on/read-off audit matched all 24 questions to their tensors and reproduced all 96 original responses word for word. [Full comparison](../selected-24-qa/REPORT.md) · [Routing and prompt audit](../selected-24-qa/tensor-audit/AUDIT.md)

The GB10 copy of this report is in `~/Documents/LongMemEval/reports/`. Its relative links open the surrounding benchmark files on that machine.
