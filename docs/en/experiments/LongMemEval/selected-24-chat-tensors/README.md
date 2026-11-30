# Separate MemT tensors for each chat

This run covers the 1,123 chat occurrences in the selected 24 LongMemEval Small cases. Each occurrence gets a fresh native MemT session, a single dated conversation as its input, and its own snapshot. The writer reads the original user and assistant turns from the [source manifest](../selected-small-24/manifest.json).

The [index](index.csv) maps each benchmark case ID, case-local chat ID and original source session ID to its tensor and verification receipt. Twelve source session IDs appear in two cases each. Each occurrence has its own file under its case directory. Paths in the index are relative to this directory.

For example, the original chat `sharegpt_4dxAHri_25` belongs to case `42ec0761` as `session-001`. Its saved tensor is [cases/42ec0761/session-001/memt.safetensors](cases/42ec0761/session-001/memt.safetensors) and its [receipt](cases/42ec0761/session-001/receipt.json) records the source hash, tensor hash, and the independent writer and restore sessions. An index row becomes `verified` after the snapshot has been restored in a separate session and its archived checksum has been checked.

The [progress file](progress.json) shows verified and total chats, the current case and chat, and any error. The worker verifies all 1,123 files again before recording completion.

The background job runs as the user service `lme-selected-chat-tensors.service`. Follow its log with `journalctl --user -fu lme-selected-chat-tensors.service`. After a reboot, bring up the local MemT server on port 30000 and run `systemctl --user start lme-selected-chat-tensors.service` to resume. The worker rechecks completed receipts and continues with the first missing chat.
