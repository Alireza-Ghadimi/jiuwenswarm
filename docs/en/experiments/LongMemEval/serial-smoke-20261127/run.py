import asyncio, hashlib, json, os, sys, time
from pathlib import Path
out=Path(__file__).resolve().parent
base=out.parent
os.environ['LME_ARCHIVE']=str(out)
sys.path.insert(0,str(base/'selected-small-24'))
import ingest as m
m.API='http://127.0.0.1:8892/v1/default/banks'
source=base/'selected-small-24'
pool=sorted(((s['length'],c['id'],s) for c in m.load(source/'manifest.json')['cases'] for s in c['sessions']),key=lambda t:t[:2])
sample=[]
for q in [.25,.5,.75]:
    size,case,s=pool[round(q*(len(pool)-1))]
    raw=(source/case/'history.md').read_bytes()[s['offset']:s['offset']+size]
    assert hashlib.sha256(raw).hexdigest()==s['sha256']
    key=case+'-'+s['document']
    target=out/key
    target.mkdir(exist_ok=True)
    m.atomic(target/'history.md',raw)
    entry=dict(id=key,handle='serial-1127-'+key,sessions=[dict(s,offset=0)],history_sha256=s['sha256'],messages=s['turns'])
    sample.append((case,s,raw.decode(),entry))
m.save(out/'manifest.json',dict(cases=[v[3] for v in sample]))
def save(mode,results):
    m.save(out/(mode+'.json'),results)
    print(mode,results[-1],flush=True)
def memt():
    sys.path.insert(0,str(base/'selected-24-chat-tensors'))
    import digest_chats as a
    from memt_sglang.client import NativeClient,load_chat_format
    from transformers import AutoTokenizer
    ck=str(m.RUNTIME/'checkpoint'); tok=AutoTokenizer.from_pretrained(ck,trust_remote_code=False,local_files_only=True)
    fmt,parser=load_chat_format(ck,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
    client=NativeClient('http://127.0.0.1:30000',timeout=300)
    _,rows=a.catalog();res=[]
    for case,s,text,entry in sample:
        start=time.monotonic()
        checksum=a.build_one(rows[case,s['document']],text,client,fmt,parser,dest=out,marker_path=out/'session.json')
        res.append(dict(chat=entry['id'],seconds=time.monotonic()-start,sha256=checksum));save('memt',res)

async def hindsight():
    from jiuwenswarm.agents.harness.common.memory.external_memory_builder import build_hindsight_provider
    res=[]
    for case,s,text,entry in sample:
        p=build_hindsight_provider({'base_url':'http://127.0.0.1:8892','bank_id':entry['handle']})
        try:
            await p.initialize(session_id=entry['handle'])
            p._client._timeout=3600
            item=p._item(text,context='dated conversation between the user and the assistant',tags=['session:'+s['document']],occurred_at=s['timestamp'])
            item.update(document_id=s['document'],metadata={'session_id':s['document'],'history_sha256':s['sha256']})
            start=time.monotonic()
            receipt=await p._client.aretain_batch(bank_id=entry['handle'],items=[item],retain_async=False)
            assert receipt.success and receipt.bank_id==entry['handle']
            retained=time.monotonic()-start
            print('Retained',entry['id'],retained,flush=True)
            while not m.verify_hindsight(entry):
                await asyncio.sleep(1)
            res.append(dict(chat=entry['id'],retain_seconds=retained,seconds=time.monotonic()-start,units=m.load(out/entry['id']/'hindsight.json')['memories']))
            save('hindsight',res)
        finally: await p.shutdown()
if sys.argv[1]=='memt': memt()
else: asyncio.run(hindsight())
