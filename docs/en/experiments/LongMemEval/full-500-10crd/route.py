"""Full LongMemEval Small replay of the selected-24 ten-control residual dot router."""
import argparse
import csv
import hashlib
import json
import math
import mmap
import os
from pathlib import Path
import shutil
import struct
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import threading
import time
from uuid import uuid4

import numpy as np
from safetensors.numpy import load_file

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
ARCH=BASE/'full-chat-tensors'
TEN=BASE/'selected-24-qa/routed-mem-t/ten-control'
MODEL=Path.home()/'.cache/mem-jiuwen'
DATA=MODEL/'benchmarks/longmemeval-cleaned/98d7416c24c778c2fee6e6f3006e7a073259d48f/longmemeval_s_cleaned.json'
def save(path,obj):
    tmp=path.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)
def read(path): return json.loads(path.read_bytes())

def inputs():
    with DATA.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
    cases=[{k:r[k] for k in ('question_id','question','question_type','answer_session_ids','haystack_session_ids')} for r in read(DATA)]
    with (ARCH/'index.csv').open() as f:
        lookup=defaultdict(list)
        for row in csv.DictReader(f):
            assert row['state']=='verified'
            lookup[row['case_id']].append(row)
    assert len(cases)==len(lookup)==500 and sum(map(len,lookup.values()))==23867
    for c in cases:
        rows=lookup[c['question_id']]
        assert [r['source_session_id'] for r in rows]==c['haystack_session_ids']
        assert all(c['haystack_session_ids'].count(s)==1 for s in c['answer_session_ids'])
    return cases,lookup

def question_path(key):
    original=TEN/key/'question.safetensors'
    return original if original.exists() else OUT/'questions'/f'{key}.safetensors'

def encode(cases):
    from transformers import AutoTokenizer
    from memt_sglang.client import NativeClient,MemTSession,load_chat_format
    ck=str(MODEL/'checkpoint')
    fmt,parser=load_chat_format(ck,tokenizer=AutoTokenizer.from_pretrained(ck,trust_remote_code=False,local_files_only=True),chat_template_kwargs={'enable_thinking':False})
    client=NativeClient('http://127.0.0.1:30000',timeout=720)
    for c in cases:
        key=c['question_id']; path=question_path(key)
        if path.is_file(): continue
        scratch=MODEL/'state'/f'lme-q-{uuid4().hex}.safetensors'
        try:
            with MemTSession(client,fmt,parser) as s:
                s.ingest(c['question'])
                result=s.save_state(scratch.name)
                assert result['publication']=='published' and result['path']==scratch.name
            tmp=path.with_suffix('.pending')
            shutil.copyfile(scratch,tmp)
            tmp.replace(path)
        finally:
            scratch.unlink(missing_ok=True)

def dot(a,b):
    return sum(float(np.einsum('i,i->',a[k].ravel(),b[k].ravel(),dtype=np.float64)) for k in sorted(a))

def residual(q,controls,gram):
    co=np.linalg.solve(gram,[dot(q,u) for u in controls])
    out={}
    for k,v in q.items():
        x=v.astype(np.float64)
        for a,u in zip(co,controls):
            x-=a*u[k].astype(np.float64)
        out[k]=x.astype(np.float32)
    return out,co

def score(row,r):
    path=ARCH/row['tensor_path']
    size=path.stat().st_size
    # Read into a page-aligned buffer without displacing the GB10 model and system caches.
    with mmap.mmap(-1,((size+4095)//4096)*4096) as data:
        fd=os.open(path,os.O_RDONLY|os.O_DIRECT)
        try:
            if os.readv(fd,[data])!=size: raise IOError(f'Incomplete tensor: {path}')
        finally:
            os.close(fd)
        with memoryview(data)[:size] as payload:
            if hashlib.sha256(payload).hexdigest()!=row['tensor_sha256']:
                raise RuntimeError(f'Hash mismatch {path}')
        length=struct.unpack_from('<Q',data)[0]
        header=json.loads(data[8:8+length]);header.pop('__metadata__',None)
        assert header.keys()==r.keys()
        vec={}
        for k,spec in header.items():
            assert spec['dtype']=='F32' and tuple(spec['shape'])==r[k].shape
            vec[k]=np.ndarray(r[k].shape,dtype='<f4',buffer=data,offset=8+length+spec['data_offsets'][0])
        val=dot(r,vec);del vec
    assert math.isfinite(val)
    return dict(chat=row['chat_id'],source_session_id=row['source_session_id'],score=val)

def run(score_only=False, start_at=1):
    (OUT/'questions').mkdir(exist_ok=True);(OUT/'cases').mkdir(exist_ok=True)
    cases,index=inputs()
    prior=read(TEN/'results.json')
    original={r['case']:r for r in prior['cases']}
    order=sorted(cases,key=lambda c:c['question_id'] not in original)
    controls=[load_file(TEN/r['tensor']) for r in prior['controls']]
    gram=np.asarray([[dot(a,b) for b in controls] for a in controls])
    np.testing.assert_allclose(gram,np.array(prior['gram']),rtol=1e-12)
    with ThreadPoolExecutor(max_workers=1) as gen, ThreadPoolExecutor(max_workers=8) as pool:
        writer=None if score_only else gen.submit(encode,cases)
        for n,c in enumerate(order,1):
            key=c['question_id'];dest=OUT/'cases'/f'{key}.json'
            if n<start_at or dest.exists():continue
            path=question_path(key)
            while not path.exists():
                if writer is not None and writer.done():writer.result()
                time.sleep(.25)
            q=load_file(path);r,co=residual(q,controls,gram)
            ranked=list(pool.map(lambda row:score(row,r),index[key]))
            ranked.sort(key=lambda row:(-row['score'],row['chat']))
            targets=[dict(**s,rank=i) for i,s in enumerate(ranked,1) if s['source_session_id'] in c['answer_session_ids']]
            assert len(targets)==len(set(c['answer_session_ids']))
            if key in original:
                old=original[key]
                assert old['question']==c['question']
                assert {t['chat']:t['rank'] for t in targets}==old['routing']['residual_dot']['ranks']
                old_scores={s['chat']:s['residual_dot'] for s in old['scores']}
                for s in ranked:
                    assert math.isclose(s['score'],old_scores[s['chat']],rel_tol=1e-10,abs_tol=1e-7)
            save(dest,dict(case=key,question=c['question'],category=c['question_type'],abstention=key.endswith('_abs'),
                           candidates=len(ranked),coefficients=co.tolist(),annotated=targets,ranking=ranked))
            if n%10==0:print(n,key,flush=True)
        if writer is not None: writer.result()

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument("--score-only",action="store_true")
    cli.add_argument("--start-at",type=int,default=1)
    args=cli.parse_args()
    run(args.score_only,args.start_at)
