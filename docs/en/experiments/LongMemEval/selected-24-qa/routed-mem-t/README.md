# routed-mem-t

From the GB10, run all 24 original questions through JiuwenSwarm, grade the answers and rebuild the comparison:

```bash
cd ~/Documents/LongMemEval/selected-24-qa
OPENBLAS_NUM_THREADS=1 ~/.cache/mem-jiuwen/swarm-venv/bin/python compare.py routed-mem-t
python3 compare.py grade-routed
python3 routed_report.py
```

For one question, append `--case 42ec0761` to the first command. The router digests only the bare question into a fresh question tensor and ranks all verified chat tensors from the same case by raw dot product, summed over the 10 memory layers in float64. A fresh native session loads the top-scoring chat and answers the original question with writes disabled. Equal scores are resolved by case-local chat ID.

[Five-condition report](dot-product/REPORT.md) · [Raw dot-product rankings](dot-product/native/) · [JiuwenSwarm answers](dot-product/turns/)

The original cosine pilot is archived separately. [Cosine ranking for the screwdriver question](native/42ec0761.json) · [Cosine pilot answer](turns/42ec0761.json)
