# Per-chat MemT archive for all 500 LongMemEval Small histories

The [index](index.csv) maps each of the 23,867 case-local chats to its source session ID, timestamp, tensor, receipt and checksum. Tensor and receipt paths are relative to this directory. The original selected 24 case directories link to their verified archives. The worker saves new tensors for the other 476 cases directly under `cases/`.

Each writer reads one dated historical conversation into an empty MemT session and saves its state. A separate session restores the state before the worker publishes the tensor and its receipt. The worker verifies the entire archive again before publishing `complete.json`. It makes no benchmark question or judge calls.

The [progress counter](progress.json) publishes verified receipts per chat. The full CSV refreshes every 128 completed chats and at completion. The original cumulative MemT and Hindsight queue was paused at the owner's request on November 24. The independent chat worker is now the only ingestion track.

The [smoke test](parallel-smoke.json) uses the same 16 real chats at each tested concurrency, including the largest input by bytes. It saves and restores each snapshot and compares its values with a serial reference. A second serial run measures how much each chat's tensor changes on a repeat. The selection accepts a relative L2 difference up to 2% or the difference measured for that same chat in the serial control, whichever is larger. It compares simultaneous GPU writes with a pipeline that overlaps exports, restores and verification while serializing GPU writes. The full archive uses the fastest configuration that passes the memory and tensor checks. These checks measure tensor reproducibility. Downstream routing and recall require separate evaluations.

The [server guard](guard.json) samples Linux MemAvailable on the GB10 every 150 ms and trips at 23 GiB, ahead of the requested 20 GiB floor. New work is admitted at 24 GiB or higher. [Worker code](parallel_chats.py)

After reboot `lme-full-chat-tensors.service` starts its guarded model service. It rechecks published receipts before processing outstanding sessions and verifies the complete 23,867-chat archive before writing `complete.json`. The cumulative-case and Hindsight services remain disabled or stopped. Only archived history is digested.
