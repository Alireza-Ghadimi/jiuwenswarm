import numpy as np,json,hashlib,math
from safetensors.numpy import load
from pathlib import Path
p=Path(__file__).resolve().parents[2];base=p/'routed-mem-t/dot-product'; qpath=p/'routed-mem-t/screwdriver-products/question.safetensors'
qb=qpath.read_bytes(); assert hashlib.sha256(qb).hexdigest()==json.loads((base/'native/42ec0761.json').read_text())['question_tensor_sha256']
q=load(qb);data=[json.loads(l) for l in (base/'results.jsonl').read_text().splitlines()];out=[]
for row in data:
 i=row['question_id'];ranking=json.loads((base/'native'/f'{i}.json').read_text())['ranking']
 hits={r['chat_id'] for r in row['routing']['annotated_hits']}
 d=np.array([r['dot_product'] for r in ranking])
 cf=[]
 for r in ranking:
  raw=(p.parent/'selected-24-chat-tensors'/r['tensor_path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['tensor_sha256']
  s=load(raw);cf.append(sum(np.einsum('i,i->',q[k].ravel(),s[k].ravel(),dtype=np.float64) for k in q))
 cf=np.array(cf);order=np.argsort(-cf)
 ids=[r['chat_id'] for r in ranking]
 own=[j+1 for j,k in enumerate(ids) if k in hits];wrong=[j+1 for j,k in enumerate(order) if ids[k] in hits]
 rho=np.corrcoef(np.arange(len(d)),np.argsort(order))[0,1]
 out.append(dict(case=i,abs=row['abstention'],rho=rho,original=own,control=wrong,first=ids[0],control_first=ids[order[0]],n=len(ids),chance=len(hits)/len(ids)))
(base/'unrelated-question-control.json').write_text(json.dumps(out,indent=2))
