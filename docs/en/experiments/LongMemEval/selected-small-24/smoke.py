"""Verify a real one-session ingestion with the production-format writers and exports."""
import asyncio
import sys
import hashlib
import urllib.error
import ingest as m

base=m.ROOT
first=m.load(m.MANIFEST)['cases'][0]; original,doc=next(m.documents(first))
m.ROOT=base/'smoke';m.MANIFEST=m.ROOT/'manifest.json'
m.ROOT.mkdir(exist_ok=True)
case={**first,'id':first['id'],'handle':'lme-smoke-small-'+first['id']+'-'+original['sha256'][:8],
      'sessions':[original], 'history_sha256':original['sha256'],'messages':original['turns']}
folder=m.ROOT/case['id'];folder.mkdir(exist_ok=True)
m.atomic(folder/'history.md',doc)
m.save(m.MANIFEST,{'source_case':first['id'],'source_session':original['document'],'cases':[case]})


async def hs():
    from jiuwenswarm.agents.harness.common.memory.external_memory_builder import build_hindsight_provider
    if (folder/'hindsight.json').exists():
        if m.digest(folder/'hindsight.md')!=m.load(folder/'hindsight.json')['markdown_sha256']:
            raise ValueError('Smoke export changed')
        return
    try:
        stored=m.api(case,'/documents/'+original['document'])
    except urllib.error.HTTPError as exc:
        if exc.code!=404:raise
    else:
        if hashlib.sha256(stored['original_text'].encode()).hexdigest()!=original['sha256']:
            raise ValueError('Existing smoke document differs from source')
        await wait_export()
        return
    p=build_hindsight_provider({'base_url':'http://127.0.0.1:8890','bank_id':case['handle']})
    try:
        await p.initialize(session_id=case['handle'])
        # Use a synchronous receipt here to test indexing without waiting behind
        # the background retain queue. The full job durably records async receipts.
        item=p._item(doc,context='dated conversation between the user and the assistant',
                     tags=['session:'+original['document']],occurred_at=original['timestamp'])
        item['document_id']=original['document']
        item['metadata']={'session_id':original['document'],'history_sha256':original['sha256']}
        p._client._timeout=3600
        res=await p._client.aretain_batch(bank_id=case['handle'],items=[item],retain_async=False)
        if not res.success or res.bank_id!=case['handle']:raise ValueError('Retain failed')
    finally:await p.shutdown()
    await wait_export()


async def wait_export():
    while not m.verify_hindsight(case):
        await asyncio.sleep(10)
    print('Verified actual retained source, memory units and Hindsight Markdown',flush=True)


if sys.argv[1]=='memt':
    m.memt()
else:
    asyncio.run(hs())
