"""Compare questions against a fixed set of session memories."""
import argparse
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
questions = {
    31: 'What is the total amount I spent on gifts for my coworker and brother?',
    1: 'What percentage discount did my Bed Bath & Beyond coupons offer?',
    6: 'How much did I pay for a three-month supply of flea and tick medication for Lola?',
    10: 'Which true crime podcast had I been binge-listening to during my commute?',
    12: 'Who did I inherit my vintage art posters from?',
    23: 'Which backup software did I decide to use with my Mac and external hard drive?',
    33: 'What pest was I planning to treat on my African violet with neem oil?',
    38: 'What kind of stone was I thinking of using to carve my first pendant?',
    41: 'When I discussed freezing my eggs, how old did I say my older sister was?',
}

args = argparse.ArgumentParser(description=__doc__)
args.add_argument('--unrelated', action='store_true')
args.add_argument('--case', default='a3332713')
options = args.parse_args()
unrelated = options.unrelated
if options.case != 'a3332713' and not unrelated:
    args.error('The source-specific questions belong to case a3332713. Use --unrelated for another case.')
if unrelated:
    questions = {
        'pulsars': 'Why do pulsars appear to blink at regular intervals?',
        'writing': 'How did ancient scribes write cuneiform signs on clay tablets?',
        'volcanoes': 'Why can a piece of pumice float on water?',
        'timekeeping': 'Why do timekeepers occasionally add a leap second?',
        'spaceflight': 'What keeps a spacecraft near a Lagrange point?',
    }

def dot(x,y):
    return float(sum(np.einsum('i,i->',x[k].ravel(),y[k].ravel(),dtype=np.float64) for k in sorted(x)))

def verified(path,sha):
    blob=path.read_bytes()
    assert hashlib.sha256(blob).hexdigest()==sha
    return load(blob)

ck=str(runtime/'checkpoint')
tok=AutoTokenizer.from_pretrained(ck,local_files_only=True,trust_remote_code=False)
fmt,parser=load_chat_format(ck,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
client=NativeClient('http://127.0.0.1:30000',timeout=180)
u=verified(root/'screwdriver-products/question.safetensors',json.loads((root/'native/42ec0761.json').read_text())['question_tensor_sha256'])
receipt=json.loads((root/'dot-product/native'/f'{options.case}.json').read_text())
uu=dot(u,u)
data={}
for target,question in questions.items():
    tmp=runtime/'state'/f'probe-{uuid4().hex}.safetensors'
    try:
        with MemTSession(client,fmt,parser) as sess:
            sess.ingest(question)
            assert sess.save_state(tmp.name)['publication']=='published'
        q=load_file(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    alpha=dot(q,u)/uu
    r={k:(q[k]-alpha*u[k].astype(np.float64)).astype(np.float32) for k in q}
    if target==31:
        prev=load_file(root/'session-031-shadows/q-new.safetensors')
        assert all(np.array_equal(prev[k],r[k]) for k in r)
    data[target]=(q,r,dot(q,q)**0.5,dot(r,r)**0.5,alpha)

rows={n:[] for n in questions}
for candidate in receipt['ranking']:
    state=verified(root.parents[1]/'selected-24-chat-tensors'/candidate['tensor_path'],candidate['tensor_sha256'])
    sn=dot(state,state)**0.5
    for n,(q,r,qn,rn,alpha) in data.items():
        raw=dot(q,state)
        score=dot(r,state)
        rows[n].append(dict(session=int(candidate['chat_id'][-3:]),raw_dot=raw,residual_dot=score,raw_cosine=raw/(qn*sn),residual_cosine=score/(rn*sn)))
assert all(len({s['session'] for s in items}) == len(receipt['ranking']) for items in rows.values())
results=[]
for n,items in rows.items():
    ranks={}
    for mode in ['raw_dot','residual_dot','raw_cosine','residual_cosine']:
        ordered=sorted(items,key=lambda x:(-x[mode],x['session']))
        ranks[mode] = {'winner': ordered[0]['session']}
        if not unrelated:
            ranks[mode]['target_rank'] = next(i for i,s in enumerate(ordered,1) if s['session']==n)
    results.append(dict(target=None if unrelated else n,question=questions[n],alpha=data[n][-1],ranks=ranks,scores=items))
filename = 'unrelated-results.json' if unrelated else 'results.json'
if options.case != 'a3332713':
    filename = f'{options.case}-{filename}'
(out/filename).write_text(json.dumps(results,indent=2)+'\n')
