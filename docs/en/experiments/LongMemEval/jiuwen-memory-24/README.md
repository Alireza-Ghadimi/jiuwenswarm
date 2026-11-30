# Jiuwen Memory on the selected 24 LongMemEval Small cases

The worker builds one Jiuwen Memory document store per case from all 1,123 dated historical sessions in the selected manifest. It verifies the SHA-256 of the case history and of each session before processing. It retains speaker labels and the recorded timestamp when dividing long sessions into extraction requests. A session receipt records the source hash, SDK write count, and all returned memory unit IDs and text. The engine can return zero new facts, including when content duplicates earlier memories.

The engine is openJiuwen-ai/agent-memory at revision `c9745268004a5734a391367c2e289c165590201b`, using its document-memory profile in process, English agent LLM extraction, local BGE-small-en embeddings (384 dimensions), and the SQLite full-text and vector index. The embedding model runs locally on CPU. The local MemT Nano server supplies ordinary stateless language model calls for extraction and answering. Personal tensors, Hindsight banks, and the personal JiuwenSwarm workspace are excluded.

After all 24 case stores pass a reopen-and-search check, the worker asks each question in a fresh, tool-free JiuwenSwarm conversation. Only the question and up to ten hits returned by Jiuwen Memory for that case are supplied. The system instructs the reader to abstain when the evidence is insufficient. The harness checks the outbound model request. The question and answer path does not load benchmark reference answers.

- [Live progress](progress.json)
- [Case memories and session receipts](cases/)
- Retrieved evidence will be saved under `recall/<case>.json`, audited replies under `turns/<case>.json`, and all final replies in `answers.jsonl`.
- The enabled user service is `lme-jiuwen-memory-24.service`. It rolls back interrupted session writes and skips completed sessions on restart.

On November 26, case 10 session 20 repeatedly exceeded the 240-second extraction deadline. The worker now allows 660 seconds per model call. When rolling back an interrupted session, it retries with shorter writes (1,900-character target instead of 7,500) and includes the source speaker and timestamp in each write. Completed session receipts are reused.
