"""Project benchmark questions off a jointly fitted ten-question control subspace."""
import hashlib
import json
import shutil
from pathlib import Path
from uuid import uuid4

import numpy as np
from safetensors import safe_open
from safetensors.numpy import load, load_file, save_file
from transformers import AutoTokenizer
from memt_sglang.client import NativeClient, MemTSession, load_chat_format

out=Path(__file__).resolve().parent
root=out.parent
archive=root.parents[1]
runtime=Path.home()/'.cache/mem-jiuwen'
questions={
    'quasicrystal':'What distinguishes a quasicrystal from an ordinary periodic crystal?',
    'laccolith':'How does a laccolith change the shape of the rock layers above it?',
    'interrobang':'Which two punctuation marks are combined in an interrobang?',
    'epicycloid':'How is an epicycloid traced by a point on a rolling circle?',
    'leap second':'Why do timekeepers occasionally add a leap second?',
    'Lagrange':'What keeps a spacecraft near a Lagrange point?',
    'triboluminescence':'What causes triboluminescence when certain materials fracture?',
    'narwhal':'Which tooth typically grows into the tusk of a narwhal?',
    'palimpsest':'How can scholars recover the earlier writing on a palimpsest?',
    'tesseract':'How many cubic cells bound a tesseract?',
}
def read(path):
    return json.loads(path.read_text())

rows=[json.loads(l) for l in (root/'dot-product/results.jsonl').read_text().splitlines()]
histories=[(archive/'selected-small-24'/r['question_id']/'history.md').read_text().casefold() for r in rows]
assert all(word.casefold() not in h for word in questions for h in histories+[r['question'].casefold() for r in rows])
ck=str(runtime/'checkpoint')
tok=AutoTokenizer.from_pretrained(ck,local_files_only=True,trust_remote_code=False)
fmt,parser=load_chat_format(ck,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
client=NativeClient('http://127.0.0.1:30000',timeout=180)
def encode(text,path):
    tmp=runtime/'state'/f'control-{uuid4().hex}.safetensors'
    try:
        with MemTSession(client,fmt,parser) as session:
            session.ingest(text)
            assert session.save_state(tmp.name)['publication']=='published'
        shutil.copyfile(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def dot(a,b):
    return sum(float(np.einsum('i,i->',a[k].ravel(),b[k].ravel(),dtype=np.float64)) for k in sorted(a))

controls=[]
manifest=[]
for i,question in enumerate(questions.values(),1):
    path=out/f'u{i:02d}.safetensors'
    encode(question,path)
    controls.append(load_file(path))
    manifest.append(dict(i=i,question=question,tensor=path.name))
gram=np.array([[dot(a,b) for b in controls] for a in controls])
assert np.linalg.matrix_rank(gram)==10
results=[]
for row in rows:
    case=row['question_id']
    folder=out/case
    folder.mkdir(exist_ok=True)
    path=folder/'question.safetensors'
    encode(row['question'],path)
    q=load_file(path)
    a=np.linalg.solve(gram,[dot(q,u) for u in controls])
    r={}
    for k in q:
        v=q[k].astype(np.float64)
        for ai,u in zip(a,controls):
            v-=ai*u[k].astype(np.float64)
        r[k]=v.astype(np.float32)
    with safe_open(path,framework='np') as f:
        save_file(r,folder/'residual.safetensors',metadata=f.metadata())
    rn=dot(r,r)**0.5
    qn=dot(q,q)**0.5
    orth=max(abs(dot(r,u))/(rn*n**0.5) for u,n in zip(controls,gram.diagonal()))
    assert orth<1e-7
    scores=[]
    for c in read(root/'dot-product/native'/f'{case}.json')['ranking']:
        blob=(archive/'selected-24-chat-tensors'/c['tensor_path']).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==c['tensor_sha256']
        s=load(blob)
        sn=dot(s,s)**0.5
        raw,res=dot(q,s),dot(r,s)
        scores.append(dict(chat=c['chat_id'],raw_dot=raw,residual_dot=res,raw_cosine=raw/(qn*sn),residual_cosine=res/(rn*sn)))
    relevant={h['chat_id'] for h in row['routing']['annotated_hits']}
    routing={}
    for metric in ('raw_dot','residual_dot','raw_cosine','residual_cosine'):
        ranked=sorted(scores,key=lambda s:(-s[metric],s['chat']))
        routing[metric]=dict(selected=ranked[0]['chat'],ranks={s['chat']:n for n,s in enumerate(ranked,1) if s['chat'] in relevant})
    results.append(dict(case=case,question=row['question'],abstention=row['abstention'],coefficients=a.tolist(),max_abs_control_cosine=orth,residual_norm=rn,question_norm=qn,routing=routing,scores=scores))
    print(case,flush=True)
(out/'results.json').write_text(json.dumps(dict(controls=manifest,gram=gram.tolist(),cases=results),indent=2)+'\n')
