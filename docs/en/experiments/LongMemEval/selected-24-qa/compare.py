"""Run the three memory conditions through the same isolated JiuwenSwarm reader as the control."""
import argparse
import asyncio
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch
from urllib.request import Request,urlopen

OUT=Path(__file__).resolve().parent
CONTROL=OUT.parent/'no-memory-qa'
sys.path.insert(0,str(CONTROL))
import run as baseline

ARMS=('tensor','hindsight','both')
COMBINED='memt-10crd-hindsight'
TOP_TWO='memt-10crd-2'
TOP_TWO_HINDSIGHT='memt-10crd-2-hindsight'
TOP_THREE='memt-10crd-3'
ROUTERS=('routed-mem-t','ten-control-routed',COMBINED,TOP_THREE,TOP_TWO,TOP_TWO_HINDSIGHT)


def selected():
    ids=baseline.read(CONTROL/'protocol.json')['selected_ids']
    qmap={q['question_id']:q for q in baseline.read(CONTROL/'questions.json')}
    if len(ids)!=len(set(ids)) or len(ids)!=24:raise ValueError('Bad selection')
    return [qmap[i] for i in ids]


def rendered_prompt(arm,row,memory):
    if arm in ('manual-routing','tensor','routed-mem-t','ten-control-routed',TOP_THREE,TOP_TWO) or not memory['evidence']:return row['question']
    return memory['evidence']+'\n\nQuestion: '+row['question']


def output_dir(arm):
    if arm == TOP_TWO_HINDSIGHT:
        return OUT/'routed-mem-t/ten-control/qa-top-two-hindsight'
    if arm == TOP_TWO:
        return OUT/'routed-mem-t/ten-control/qa-top-two'
    if arm == TOP_THREE:
        return OUT/'routed-mem-t/ten-control/qa-top-three'
    if arm == COMBINED:
        return OUT/'routed-mem-t/ten-control/qa-hindsight'
    if arm == 'ten-control-routed':
        return OUT/'routed-mem-t/ten-control/qa'
    if arm == 'routed-mem-t':
        return OUT/arm/'dot-product'
    return OUT/arm


async def answers(arm, case_id=None):
    import httpx
    destination=output_dir(arm)
    for name in ['turns','grades','native']:(destination/name).mkdir(parents=True,exist_ok=True)
    baseline.OUT=destination
    prompts=[]; by_prompt={}
    questions = [q for q in selected() if case_id is None or case_id == q['question_id']]
    if not questions:
        raise ValueError(f'Unknown selected case {case_id}')
    for q in questions:
        i=q['question_id']
        if arm in ROUTERS and arm not in (COMBINED,TOP_TWO_HINDSIGHT):
            rec={}
        elif arm=='manual-routing':
            route=baseline.read(destination/'routes.json')[i]
            assert route['question']==q['question']
            rec={'tensor_sha256':route['mean_sha256']}
        elif arm=='tensor':
            archive=baseline.read(OUT.parent/'selected-small-24'/i/'memt.json')
            rec={'tensor_sha256':archive['sha256']}
        else:
            rec=baseline.read(OUT/'recall'/(i+'.json'))
            assert rec['question']==q['question'] and hashlib.sha256(rec['evidence'].encode()).hexdigest()==rec['evidence_sha256']
        prompt=rendered_prompt(arm,q,rec)
        if prompt in by_prompt:raise ValueError('Ambiguous case mapping')
        by_prompt[prompt]=(i,rec)
        prompts.append({'question_id':i,'question':prompt})
    if arm=='hindsight':
        await baseline.answer(prompts)
        return
    # Use the same JiuwenSwarm agent and model call checks. Its model transport
    # translates the two chat messages to the native client for tensor-bound requests.
    with ExitStack() as resources:
        python=Path.home()/'.cache/mem-jiuwen/memt-venv/bin/python'
        proc=resources.enter_context(subprocess.Popen([str(python),'-u',str(OUT/'native_reader.py')],
                                             stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True))
        resources.callback(proc.stdin.close)
        async def native_transport(client,request,**kwargs):
            b=json.loads(request.content)
            system,user=b['messages']
            assert str(request.url)==baseline.URL+'/chat/completions' and not b.get('tools') and not b.get('stream')
            assert system=={'role':'system','content':baseline.SYSTEM} and user['role']=='user'
            i,rec=by_prompt[user['content']]
            job=dict(mode=arm,qid=i,system=system['content'],prompt=user['content'],tensor_sha256=rec.get('tensor_sha256'),
                     temperature=b['temperature'],max_tokens=b.get('max_tokens',b.get('max_completion_tokens')))
            if arm == COMBINED:
                job['routing_question']=rec['question']
            assert job['temperature']==0 and job['max_tokens']==500
            proc.stdin.write(json.dumps(job)+'\n');proc.stdin.flush()
            line=await asyncio.to_thread(proc.stdout.readline)
            if not line:raise RuntimeError('Native MemT worker exited')
            result=json.loads(line)
            if 'error' in result:raise RuntimeError(result['error'])
            assert result['restored'] and result['read_enabled'] 
            expected_sha = result['ranking'][0]['tensor_sha256'] if arm in ROUTERS else job['tensor_sha256']
            if arm in (TOP_TWO,TOP_THREE,TOP_TWO_HINDSIGHT):
                expected_sha=result['mean_sha256']
            assert result['tensor_sha256']==expected_sha
            assert not result['memory_updated']
            baseline.write(destination/'native'/(i+'.json'),dict(**result,
                           prompt_sha256=hashlib.sha256(job['prompt'].encode()).hexdigest()))
            completion_id=result['request_id'] or result['native_session']
            stop='stop' if result['finish_reason']=='eos' else result['finish_reason']
            inp,out=result['input_tokens'],result['output_tokens']
            message={'role':'assistant','content':result['answer']}
            return httpx.Response(200,request=request,json=dict(id=completion_id,object='chat.completion',
                created=int(time.time()),model=baseline.MODEL,choices=[dict(index=0,message=message,finish_reason=stop)],
                usage=dict(prompt_tokens=inp,completion_tokens=out,total_tokens=inp+out)))
        with patch.object(httpx.AsyncClient,'send',native_transport):
            await baseline.answer(prompts)


def grade(arms=ARMS):
    questions=selected(); refs=baseline.read(CONTROL/'references.json')
    rubric=baseline.grader_prompt()
    for row in questions:
        i=row['question_id']; ref=refs[i]
        for arm in arms:
            turn=baseline.read(output_dir(arm)/'turns'/(i+'.json'))
            path=output_dir(arm)/'grades'/(i+'.json')
            if path.exists():
                assert baseline.read(path)['hypothesis']==turn['hypothesis']
                continue
            prompt=rubric(ref['type'],row['question'],ref['answer'],turn['hypothesis'],abstention='_abs' in i)
            payload=dict(model=baseline.MODEL,messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=10,n=1)
            req=Request(baseline.URL+'/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=120) as response:res=json.load(response)
            verdict=res['choices'][0]['message']['content'].strip()
            assert verdict.lower().rstrip('.!') in ('yes','no'),verdict
            baseline.write(path,dict(question_id=i,hypothesis=turn['hypothesis'],raw_judgment=verdict,
                autoeval_label=dict(model=baseline.MODEL,label='yes' in verdict.lower()),completion_id=res['id']))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('task',choices=[*ARMS,*ROUTERS,'manual-routing','grade','grade-routed','grade-ten-control','grade-10crd-hindsight','grade-10crd-3','grade-10crd-2','grade-10crd-2-hindsight'])
    cli.add_argument('--case', dest='case_id', help='Selected question ID for an answer run')
    args=cli.parse_args()
    task=args.task
    if task in ('grade','grade-routed','grade-ten-control','grade-10crd-hindsight','grade-10crd-3','grade-10crd-2','grade-10crd-2-hindsight') and args.case_id:
        cli.error('--case is available for answer runs')
    if task=='grade-10crd-2-hindsight':grade((TOP_TWO_HINDSIGHT,))
    elif task=='grade-10crd-2':grade((TOP_TWO,))
    elif task=='grade-10crd-3':grade((TOP_THREE,))
    elif task=='grade-10crd-hindsight':grade((COMBINED,))
    elif task=='grade-ten-control':grade(('ten-control-routed',))
    elif task=='grade-routed':grade(('routed-mem-t',))
    elif task=='grade':grade()
    else:asyncio.run(answers(task,args.case_id))
