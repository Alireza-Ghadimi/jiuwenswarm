"""Gift and screwdriver projection tests on the shared, case-specific session 31."""
import json
import hashlib
import shutil
from pathlib import Path
from uuid import uuid4
import numpy as np
from safetensors import safe_open
from safetensors.numpy import load_file, save_file
from transformers import AutoTokenizer
from memt_sglang.client import NativeClient, MemTSession, load_chat_format

out=Path(__file__).resolve().parent
archive=out.parents[2]/'selected-24-chat-tensors/{}'.format('cases/a3332713/session-031')
runtime=Path.home()/'.cache/mem-jiuwen'
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def dot(a,b):
    return sum(np.einsum('i,i->',a[k].ravel(),b[k].ravel(),dtype=np.float64) for k in sorted(a))

def read(p):
    return json.loads(p.read_bytes())

original=archive/'memt.safetensors'
assert sha(original)==read(archive/'receipt.json')['tensor_sha256']
s=load_file(original)
with safe_open(original,framework='np') as f:
    metadata=f.metadata()
ck=str(runtime/'checkpoint')
tok=AutoTokenizer.from_pretrained(ck,local_files_only=True,trust_remote_code=False)
fmt,parser=load_chat_format(ck,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
client=NativeClient('http://127.0.0.1:30000',timeout=180)
receipt=read(out.parent/'dot-product/native/a3332713.json')
question=read(out.parent/'dot-product/turns/a3332713.json')['question']
scratch=runtime/'state'/f'fullprobe-{uuid4().hex}.safetensors'
try:
    with MemTSession(client,fmt,parser) as session:
        session.ingest(question)
        assert session.save_state(scratch.name)['publication']=='published'
    gift=load_file(scratch)
    gift_hash=sha(scratch)
finally:
    scratch.unlink(missing_ok=True)
control=out.parent/'screwdriver-products/question.safetensors'
assert sha(control)==read(out.parent/'native/42ec0761.json')['question_tensor_sha256']
results={'prompt':'what do you remember','recipe':'project each independent data row onto question via one scalar for all layers of original s: shadow=(s dot q)/(q dot q) times q','gift_question':question,'gift_export_hash':gift_hash,'gift_original_hash':receipt['question_tensor_sha256'],'projections':{},'answers':{}}
assert np.isclose(dot(s,gift), next(x['dot_product'] for x in receipt['ranking'] if x['chat_id']=='session-031'),rtol=1e-6)
for name,q in [('screwdriver',load_file(control)),('gift',gift)]:
    alpha=dot(s,q)/dot(q,q)
    shadow={k:(q[k].astype(np.float64)*alpha).astype(np.float32) for k in s}
    remainder={k:(s[k]-shadow[k]) for k in s}
    assert abs(dot(remainder,q))/np.sqrt(dot(s,s)*dot(q,q))<1e-6
    assert all(np.allclose(shadow[k]+remainder[k],s[k],atol=1e-5,rtol=1e-5) for k in s)
    for label,state in [('shadow',shadow),('remainder',remainder)]:
        save_file(state,out/f'{name}-{label}.safetensors',metadata=metadata)
    results['projections'][name]={'alpha':alpha,'fraction_of_original_squared_norm':dot(shadow,shadow)/dot(s,s)}
for name in ['original','screwdriver-remainder','gift-remainder','gift-shadow','screwdriver-shadow']:
    src=original if name=='original' else out/f'{name}.safetensors'
    scratch=runtime/'state'/f'fullprobe-{uuid4().hex}.safetensors'
    try:
        shutil.copyfile(src,scratch)
        with MemTSession(client,fmt,parser) as session:
            assert session.load_state(scratch.name)['has_memory'] and session.memory_read
            r=session.chat(results['prompt'],enable_memory=False,enable_thinking=False,return_dict=True,max_new_tokens=1024,sampling={'temperature':0})
            assert not r['memory_updated'] and not r['committed_turns'] and not r['tool_calls']
            results['answers'][name]=dict(answer=r['answer'],session=session.id,input_tokens=r['input_tokens'],stop=r['finish_reason'],sha256=sha(scratch))
            print(name,repr(r['answer'])[:400],flush=True)
    finally:
        scratch.unlink(missing_ok=True)
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
