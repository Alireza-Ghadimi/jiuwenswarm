"""Freeze one read-only JiuwenSwarm Hindsight retrieval per benchmark question."""
import asyncio
import hashlib
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
sys.path.insert(0,str(BASE/'no-memory-qa'))
import run as control
sys.path.insert(0,str(BASE))
from job_state import cases, check_pair, folder
from ingest import api


async def main():
    control.STATE.mkdir(exist_ok=True)
    os.environ['JIUWENSWARM_HOME']=str(control.STATE/'jiuwen')
    os.chdir(control.STATE)
    from jiuwenswarm.agents.harness.common.memory.external_memory_builder import build_hindsight_provider
    selected=cases()[:24]
    questions={r['question_id']:r['question'] for r in control.read(control.OUT/'questions.json')}
    assert [r['id'] for r in selected]==control.read(control.OUT/'protocol.json')['selected_ids']
    (OUT/'recall').mkdir(exist_ok=True)
    for row in selected:
        qid=row['id']; question=questions[qid]; path=folder(row)
        tensor,archive=check_pair(path,row)
        stats=api(row,'/stats?refresh=true')
        assert stats['total_nodes']==archive['memories'] and stats['total_documents']==row['sessions']
        assert not any(stats.get(k) for k in ('pending_operations','pending_consolidation','failed_operations','failed_consolidation'))
        dest=OUT/'recall'/(qid+'.json')
        if dest.exists():
            old=control.read(dest)
            assert old['question']==question and old['bank']==row['handle'] and old['tensor_sha256']==tensor['sha256']
            continue
        provider=build_hindsight_provider(dict(base_url='http://127.0.0.1:8890',bank_id=row['handle'],
            auto_retain=False,prefetch_method='recall',budget='mid',recall_max_tokens=4096,recall_max_chunk_tokens=0))
        await provider.initialize(session_id='question-only-'+qid)
        real=provider._client.arecall
        result_ids=[]
        async def observed(**kw):
            assert kw['bank_id']==row['handle'] and kw['query']==question
            resp=await real(**kw)
            result_ids.extend(str(r.id) for r in resp.results if r.text)
            return resp
        try:
            with patch.object(provider._client,'arecall',observed):
                text=await provider.prefetch(question)
        finally:
            await provider.shutdown()
        frozen_ids=set(re.findall(r'^Memory ID: `([0-9a-f-]{36})`$',(path/'hindsight.md').read_text(),re.M))
        assert len(frozen_ids)==archive['memories'] and set(result_ids)<=frozen_ids
        if bool(result_ids)!=bool(text):raise RuntimeError('Hindsight evidence rendering mismatch')
        control.write(dest,dict(question_id=qid,question=question,bank=row['handle'],bank_units=len(frozen_ids),
            ids=result_ids,evidence=text,evidence_sha256=hashlib.sha256(text.encode()).hexdigest(),
            tensor_sha256=tensor['sha256'],bank_export_sha256=archive['markdown_sha256']))
        print(f'{qid} {len(result_ids)} verified memories retrieved',flush=True)


if __name__=='__main__':asyncio.run(main())
