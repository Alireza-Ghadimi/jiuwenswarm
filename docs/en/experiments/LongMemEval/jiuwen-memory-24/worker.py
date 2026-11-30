import asyncio
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from memory import ROOT, Context, open_memory

DATA = ROOT.parent/'selected-small-24'
CONTROL = ROOT.parent/'no-memory-qa'
sys.path.insert(0, str(CONTROL))
import run as harness

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def progress(phase, **fields):
    harness.write(ROOT/'progress.json',dict(phase=phase,updated_utc=now(),**fields))

def chunks(doc, stamp, *, retry=False):
    turn_limit, write_limit = (1500, 1900) if retry else (6000, 7500)
    # Preserve speakers and dates even when a long turn needs multiple writes.
    parts = re.split(r'^### (User|Assistant|System)\s*$',doc,flags=re.M)
    if len(parts)<3 or 'Recorded date:' not in parts[0]:
        raise ValueError('Unexpected history format')
    buffer = ''
    for role, body in zip(parts[1::2],parts[2::2]):
        for start in range(0,len(body),turn_limit):
            turn = f'{role}: {body[start:start+turn_limit].strip()}\n'
            if buffer and len(buffer)+len(turn)>write_limit:
                yield f'Recorded date: {stamp}\n{buffer}'
                buffer = ''
            buffer += turn
    if buffer:
        yield f'Recorded date: {stamp}\n{buffer}'

def verify(store,case,receipts):
    probe = next(unit for rec in receipts for unit in rec['units'] if unit['content'])
    api,scope,sec = open_memory(store,case)
    try:
        hits=api.search(probe['content'],Context(scope),security=sec,top_k=10).items
        if not any(h.content for h in hits):
            raise ValueError(f'Empty reopened memory for {case}')
        known={unit['id'] for rec in receipts for unit in rec['units']}
        if not any(h.unit_id in known for h in hits):
            raise ValueError(f'Reopened store returned no recorded unit for {case}')
    finally:
        api.close()

def ingest(case,index,done_before):
    key=case['id']
    base=ROOT/'cases'/key
    receipts_dir=base/'receipts'
    receipts_dir.mkdir(parents=True,exist_ok=True)
    store=base/'memory'
    store.mkdir(exist_ok=True)
    source=(DATA/key/'history.md').read_bytes()
    assert hashlib.sha256(source).hexdigest()==case['history_sha256']
    receipts=[]
    for n,s in enumerate(case['sessions']):
        doc=s['document']
        path=receipts_dir/(doc+'.json')
        backup=base/(doc+'.rollback')
        if path.exists():
            if backup.exists(): shutil.rmtree(backup)
            receipt=harness.read(path)
            assert receipt['case']==key and receipt['source_sha256']==s['sha256']
            receipts.append(receipt)
            continue
        progress('ingesting',case=key,case_number=index,session=doc,completed_sessions=done_before+n,total_sessions=1123)
        retry = backup.exists()
        if retry:
            shutil.rmtree(store)
            shutil.copytree(backup,store)
        else:
            staging=base/'backup.tmp'
            if staging.exists(): shutil.rmtree(staging)
            shutil.copytree(store,staging)
            staging.rename(backup)
        raw=source[s['offset']:s['offset']+s['length']]
        assert hashlib.sha256(raw).hexdigest()==s['sha256']
        api,scope,sec=open_memory(store,key)
        facts=[]
        writes=list(chunks(raw.decode(),s['timestamp'],retry=retry))
        assert writes
        try:
            for text in writes:
                units=api.add(text,scope,security=sec,system_metadata={'infer':True},occurred_at=datetime.fromisoformat(s['timestamp']))
                facts.extend(dict(id=u.id,content=u.content) for u in units)
        finally:
            api.close()
        receipt=dict(case=key,session=doc,source_session=s['source_session_id'],source_sha256=s['sha256'],
                     writes=len(writes),units=facts,finished=now())
        harness.write(path,receipt)
        receipts.append(receipt)
        shutil.rmtree(backup)
    verify(store,key,receipts)
    harness.write(base/'ingested.json',dict(case=key,source_sha256=case['history_sha256'],sessions=len(receipts),
                  returned_units=sum(len(r['units']) for r in receipts),verified=now()))

def ask(cases):
    questions={q['question_id']:q['question'] for q in harness.read(CONTROL/'questions.json')}
    prompts=[]
    (ROOT/'turns').mkdir(exist_ok=True)
    (ROOT/'recall').mkdir(exist_ok=True)
    for c in cases:
        key=c['id']
        assert harness.read(ROOT/'cases'/key/'ingested.json')['sessions']==len(c['sessions'])
        question=questions[key]
        api,scope,sec=open_memory(ROOT/'cases'/key/'memory',key)
        try:
            hits=api.search(question,Context(scope),security=sec,top_k=10).items
            evidence=[dict(unit_id=h.unit_id,score=h.score,content=h.content or h.overview or h.abstract) for h in hits]
        finally:
            api.close()
        harness.write(ROOT/'recall'/(key+'.json'),dict(question=question,case=key,evidence=evidence))
        prompt='Retrieved memories:\n'+json.dumps([e['content'] for e in evidence],ensure_ascii=False)+'\n\nQuestion: '+question
        prompts.append(dict(question_id=key,question=prompt))
    harness.OUT=ROOT
    harness.STATE=ROOT/'isolated-harness'
    harness.SYSTEM='Answer in one concise sentence using only the supplied retrieved memories. If they are insufficient, say you do not know.'
    asyncio.run(harness.answer(prompts))
    answers=[dict(case=c['id'],question=questions[c['id']],answer=harness.read(ROOT/'turns'/(c['id']+'.json'))['hypothesis']) for c in cases]
    harness.write(ROOT/'answers.jsonl',harness.jsonl(answers))
    progress('complete',cases=24,completed_sessions=1123,answers=len(answers))

def main():
    cases=harness.read(DATA/'manifest.json')['cases']
    ids=[c['id'] for c in cases]
    assert ids==(Path.home()/'Mem-Jiuwen/test-id.md').read_text().split() and len(set(ids))==24
    assert sum(len(c['sessions']) for c in cases)==1123
    total=0
    for index,c in enumerate(cases,1):
        ingest(c,index,total)
        total+=len(c['sessions'])
    progress('answering',cases=24,completed_sessions=total)
    ask(cases)

if __name__=='__main__':
    main()
