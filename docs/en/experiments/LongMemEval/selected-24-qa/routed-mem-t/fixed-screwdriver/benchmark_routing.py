"""Evaluate a fixed screwdriver projection on each real question's candidate sessions."""
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
from safetensors.numpy import load, load_file
from transformers import AutoTokenizer
from memt_sglang.client import NativeClient, MemTSession, load_chat_format

out = Path(__file__).resolve().parent
root = out.parent
runtime = Path.home()/'.cache/mem-jiuwen'
checkpoint = str(runtime/'checkpoint')
tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
fmt, parser = load_chat_format(checkpoint, tokenizer=tokenizer, chat_template_kwargs={'enable_thinking':False})
client = NativeClient('http://127.0.0.1:30000', timeout=180)

def verified(path, checksum):
    blob = path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == checksum
    return load(blob)

def dot(a,b):
    return sum(float(np.einsum('i,i->',a[k].ravel(),b[k].ravel(),dtype=np.float64)) for k in sorted(a))

control_id = '42ec0761'
u = verified(root/'screwdriver-products/question.safetensors',json.loads((root/'native'/f'{control_id}.json').read_text())['question_tensor_sha256'])
uu = dot(u,u)
previous = {x['case']:x for x in json.loads((root/'dot-product/projection-probe.json').read_text())}
results = []
for line in (root/'dot-product/results.jsonl').read_text().splitlines():
    row = json.loads(line)
    case = row['question_id']
    candidates = json.loads((root/'dot-product/native'/f'{case}.json').read_text())['ranking']
    relevant = [v['chat_id'] for v in row['routing']['annotated_hits']]
    result = dict(case=case,question=row['question'],abstention=row['abstention'],annotated_sessions=relevant,candidates=len(candidates))
    results.append(result)
    if case==control_id:
        result['status']='self-projection has zero residual'
        continue
    tmp = runtime/'state'/f'residual-benchmark-{uuid4().hex}.safetensors'
    try:
        with MemTSession(client,fmt,parser) as session:
            session.ingest(row['question'])
            assert session.save_state(tmp.name)['publication']=='published'
        q=load_file(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    alpha=dot(q,u)/uu
    r={k:(q[k]-alpha*u[k].astype(np.float64)).astype(np.float32) for k in q}
    qn,rn=dot(q,q)**0.5,dot(r,r)**0.5
    scores=[]
    for c in candidates:
        s=verified(root.parents[1]/'selected-24-chat-tensors'/c['tensor_path'],c['tensor_sha256'])
        sn=dot(s,s)**0.5
        raw,res=dot(q,s),dot(r,s)
        scores.append(dict(chat=c['chat_id'],tensor_path=c['tensor_path'],raw_dot=raw,residual_dot=res,raw_cosine=raw/(qn*sn),residual_cosine=res/(rn*sn)))
    result.update(alpha=alpha,scores=scores,routing={})
    for metric in ['raw_dot','residual_dot','raw_cosine','residual_cosine']:
        ranking=sorted(scores,key=lambda x:(-x[metric],x['chat']))
        hits={s['chat']:i for i,s in enumerate(ranking,1) if s['chat'] in relevant}
        result['routing'][metric]=dict(selected=ranking[0]['chat'],annotated_ranks=hits)
        if metric=='raw_dot':
            result['raw_order_reproduced'] = [s['chat'] for s in ranking]==[c['chat_id'] for c in candidates]
            result['raw_top_reproduced'] = ranking[0]['chat']==candidates[0]['chat_id']
            result['max_raw_relative_drift'] = max(abs(v['raw_dot']/c['dot_product']-1) for v,c in zip(scores,candidates))
        if case in previous and metric=='residual_dot':
            result['prior_dot_evidence_ranks_reproduced'] = hits==previous[case]['projected']
    print(case,flush=True)
assert len(results)==24
(out/'benchmark-routing.json').write_text(json.dumps(results,indent=2)+'\n')
