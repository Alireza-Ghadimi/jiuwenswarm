"""Remove a fixed control-question direction before dot-product routing."""
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import numpy as np
from safetensors.numpy import load
from transformers import AutoTokenizer
from memt_sglang.client import NativeClient, MemTSession, load_chat_format

out = Path(__file__).resolve().parent
runtime = Path.home()/'.cache/mem-jiuwen'
def dot(a,b):
    return sum(np.einsum('i,i->', a[k].ravel(), b[k].ravel(), dtype=np.float64) for k in sorted(a))

def verified(path, checksum):
    blob = path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == checksum
    return load(blob)

def read(path):
    return json.loads(path.read_bytes())

ck = str(runtime/'checkpoint')
tok = AutoTokenizer.from_pretrained(ck, local_files_only=True, trust_remote_code=False)
fmt, parser = load_chat_format(ck, tokenizer=tok, chat_template_kwargs={'enable_thinking': False})
client = NativeClient('http://127.0.0.1:30000', timeout=180)
u = verified(out.parent/'screwdriver-products/question.safetensors', read(out/'native/42ec0761.json')['question_tensor_sha256'])
uu = dot(u,u)
results = []
for row in map(json.loads, (out/'results.jsonl').read_text().splitlines()):
    i = row['question_id']
    if i == '42ec0761' or row['abstention']:
        continue
    receipt = read(out/'native'/f'{i}.json')
    tmp = runtime/'state'/f'lme-projection-{uuid4().hex}.safetensors'
    try:
        with MemTSession(client, fmt, parser) as session:
            session.ingest(row['question'])
            assert session.save_state(tmp.name)['publication'] == 'published'
        blob = tmp.read_bytes()
        same_export = hashlib.sha256(blob).hexdigest() == receipt['question_tensor_sha256']
        q = load(blob)
    finally:
        tmp.unlink(missing_ok=True)
    alpha = dot(q,u)/uu
    ranks = []
    raw_ranks = []
    for r in receipt['ranking']:
        s = verified(out.parents[2]/'selected-24-chat-tensors'/r['tensor_path'], r['tensor_sha256'])
        raw = dot(q,s)
        raw_ranks.append((raw, r['chat_id']))
        ranks.append((raw-alpha*dot(u,s),r['chat_id']))
    ranks.sort(key=lambda x:(-x[0],x[1]))
    raw_ranks.sort(key=lambda x:(-x[0],x[1]))
    old = row['routing']['annotated_hits']
    relevant = {r['chat_id'] for r in old}
    results.append(dict(case=i, original={cid:j for j,(_,cid) in enumerate(raw_ranks,1) if cid in relevant},
                        same_export=same_export, reproduces_ranking=[cid for _,cid in raw_ranks]==[r['chat_id'] for r in receipt['ranking']],
                        projected={cid:j for j,(_,cid) in enumerate(ranks,1) if cid in relevant}))
    print(i, results[-1],flush=True)
assert len(results)==17
(out/'projection-probe.json').write_text(json.dumps(results, indent=2)+'\n')
