"""Smoke-test parallel native MemT writes, or run the approved full-chat workload."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import urllib.request

out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'selected-24-chat-tensors'))
os.environ['LME_FULL_CHAT_TENSORS']='1'
import digest_chats as arch
from guarded_server import available
sys.path.append(str(out.parent))
from memt_sglang.client import NativeClient,load_chat_format
from transformers import AutoTokenizer

url='http://127.0.0.1:30000'
local=threading.local()
ingest_lock=threading.Lock()
ck=str(arch.RUNTIME/'checkpoint')

def init():
    tokenizer=AutoTokenizer.from_pretrained(ck,local_files_only=True,trust_remote_code=False)
    return load_chat_format(ck,tokenizer=tokenizer,chat_template_kwargs={'enable_thinking':False})

def ready():
    for _ in range(180):
        try:
            with urllib.request.urlopen(url+'/health',timeout=4) as resp:
                if resp.status==200: return
        except OSError: pass
        time.sleep(3)
    raise RuntimeError('MemT health check timed out')

def work(item,dest,pipelined):
    row,doc=item
    if not hasattr(local,'client'):
        local.client=NativeClient(url,timeout=360)
    marker=out/f'writer-{threading.current_thread().name}.json'
    return arch.build_one(row,doc,local.client,fmt,parser,dest=dest,marker_path=marker,ingest_guard=ingest_lock if pipelined else None)

def cleanup_sessions():
    client=NativeClient(url,timeout=20)
    for path in [arch.MARKER,*out.glob('writer-*.json')]:
        arch.recover_session(client,path)

def measured_run(width, tasks, dest, accept, initial=False, pipelined=False):
    start=time.monotonic()
    minimum=available()
    finished=0
    peak=0
    stream=iter(tasks)
    with ThreadPoolExecutor(max_workers=width,thread_name_prefix='memt') as pool:
        pending={}
        exhausted=False
        while pending or not exhausted:
            free=available()
            minimum=min(minimum,free)
            if free<23: raise RuntimeError(f'Memory guard at {free:.2f} GiB')
            while not exhausted and len(pending)<width and free>=24:
                item=next(stream,None)
                if item is None:
                    exhausted=True
                else:
                    key=(item[0]['case_id'],item[0]['chat_id'])
                    pending[pool.submit(work,item,dest,pipelined)]=key
            peak=max(peak,len(pending))
            if not pending and not exhausted:
                if initial:raise RuntimeError('Smoke-test admission below 24 GiB')
                time.sleep(1)
                continue
            done,_=wait(pending,timeout=.2,return_when=FIRST_COMPLETED)
            for f in done:
                key=pending.pop(f)
                accept(key,f.result());finished+=1
    elapsed=time.monotonic()-start
    return dict(writers=width,pipelined=pipelined,verified=finished,peak_outstanding=peak,seconds=round(elapsed,2),
                chats_per_hour=round(3600*finished/elapsed,1),min_available_gib=round(minimum,3))

def get_sample(cases,rows):
    full=[(s['length'],c,s) for c in cases[24:] for s in c['sessions']]
    full.sort(key=lambda x:x[0])
    quantiles=[.15,.35,.5,.65,.75,.85,.9,.95,.1,.2,.3,.4,.6,.8,.99,1.]
    data=[]
    for q in quantiles:
        _,case,s=full[round(q*(len(full)-1))]
        with (arch.FULL_SOURCE/case['id']/'history.md').open('rb') as f:
            f.seek(s['offset']);raw=f.read(s['length'])
        assert hashlib.sha256(raw).hexdigest()==s['sha256']
        data.append((rows[case['id'],s['document']],raw.decode()))
    return data

def compare(base,other,items):
    import numpy as np
    from safetensors.numpy import load_file
    worst=0.
    for row,_ in items:
        a=load_file(base/row['tensor_path']);b=load_file(other/row['tensor_path'])
        assert a.keys()==b.keys()
        error=denom=0.
        for k in a:
            assert a[k].shape==b[k].shape and np.isfinite(b[k]).all()
            diff=b[k]-a[k]
            error+=float(np.sum(np.square(diff,dtype=np.float64)))
            denom+=float(np.sum(np.square(a[k],dtype=np.float64)))
        worst=max(worst,math.sqrt(error/denom))
    return worst

def smoke(cases,rows):
    sample=get_sample(cases,rows)
    report=dict(sample=[(r['case_id'],r['chat_id'],len(raw.encode())) for r,raw in sample],trials=[])
    with tempfile.TemporaryDirectory(dir=out,prefix='.smoke-') as scratch:
        baseline=Path(scratch)/'concurrent-1'
        configurations=[(w,False) for w in (1,2,4,8,16)] + [(w,True) for w in (2,4,8,16)]
        for width,pipelined in configurations:
            dest=Path(scratch)/f"{'pipeline' if pipelined else 'concurrent'}-{width}"
            try:
                result=measured_run(width,sample,dest,lambda *_:None,initial=True,pipelined=pipelined)
                result['max_relative_l2_vs_serial']=compare(baseline,dest,sample)
                result['passed']=result['max_relative_l2_vs_serial']<=0.02 and result['min_available_gib']>=20
            except Exception as exc:
                result=dict(writers=width,pipelined=pipelined,passed=False,error=str(exc))
                cleanup_sessions()
            report['trials'].append(result)
            arch.save(out/'parallel-smoke.json',report)
            print(result,flush=True)
            if 'error' in result or available()<24:break
        if report['trials'][0].get('passed') and available() >= 24:
            repeat_dest = Path(scratch)/'serial-repeat'
            repeat = measured_run(1, sample, repeat_dest, lambda *_: None, initial=True)
            serial_errors = [compare(baseline, repeat_dest, [item]) for item in sample]
            repeat['per_chat_relative_l2'] = serial_errors
            repeat['max_relative_l2_vs_serial'] = max(serial_errors)
            report['serial_repeat'] = repeat
            for trial in report['trials']:
                if trial.get('verified') != len(sample):
                    continue
                kind = 'pipeline' if trial['pipelined'] else 'concurrent'
                dest = Path(scratch)/f"{kind}-{trial['writers']}"
                errors = [compare(baseline, dest, [item]) for item in sample]
                trial['per_chat_relative_l2'] = errors
                trial['within_serial_repeat_tolerance'] = trial['min_available_gib'] >= 20 and all(
                    diff <= max(0.02, serial_diff) + 1e-10 for diff, serial_diff in zip(errors, serial_errors))
                trial['within_fixed_2_percent'] = trial['passed']
                trial['passed'] = trial['passed'] or trial['within_serial_repeat_tolerance']
        valid=[r for r in report['trials'] if r['passed']]
        if not valid: raise RuntimeError('No validated configuration')
        winner=max(valid,key=lambda x:x['chats_per_hour'])
        report['selected_writers']=winner['writers']
        report['selected_pipelined']=winner['pipelined']
        arch.save(out/'parallel-smoke.json',report)

def production(cases,rows):
    smoke_result=arch.load(out/'parallel-smoke.json')
    width=smoke_result['selected_writers']
    previous=arch.load(arch.STATUS) if arch.STATUS.exists() else {}
    arch.save(arch.STATUS,dict(state='checking existing snapshot receipts',updated_utc=arch.now(),
        total=len(rows),verified=previous.get('verified',0),writers=width,error=None))
    completed={}
    for key,row in rows.items():
        value=arch.verified(row)
        if value: completed[key]=value
    arch.write_index(rows,completed)
    def jobs():
        for case in cases[24:]:
            for chat,text in arch.documents(case,arch.FULL_SOURCE):
                key=case['id'],chat['document']
                if key not in completed: yield rows[key],text
    from job_state import dashboard
    last_dashboard=0.0
    start=time.monotonic(); start_n=len(completed)
    def status(state,key=('', '')):
        nonlocal last_dashboard
        arch.save(arch.STATUS,dict(state=state,updated_utc=arch.now(),total=len(rows),verified=len(completed),
            current_case=key[0],current_chat=key[1],writers=width,available_gib=round(available(),2),
            run_hours=(time.monotonic()-start)/3600,newly_verified=len(completed)-start_n,error=None))
        if state!='digesting independent chats' or time.monotonic()-last_dashboard>=60:
            dashboard(); last_dashboard=time.monotonic()
    def accept(key,value):
        completed[key]=value
        status('digesting independent chats',key)
        if len(completed)%128==0: arch.write_index(rows,completed)
    status('starting independent chat ingestion')
    try:
        measured_run(width,jobs(),out,accept,pipelined=smoke_result['selected_pipelined'])
    except Exception as exc:
        arch.write_index(rows,completed)
        arch.progress('error; retry scheduled',rows,completed,error=str(exc))
        dashboard()
        raise
    arch.write_index(rows,completed)
    status('final archive verification')
    assert len(completed)==len(rows)==23867
    for key,row in rows.items():
        if arch.verified(row)!=completed[key]: raise RuntimeError(f'Invalid final archive {key}')
    status('complete');arch.save(out/'complete.json',dict(verified=len(rows),at=arch.now()))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('smoke','run'));mode=ap.parse_args().mode
    with arch.locked(out/'worker.lock'):
        ready();fmt,parser=init();cleanup_sessions();cases,rows=arch.catalog()
        (smoke if mode=='smoke' else production)(cases,rows)
