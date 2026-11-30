"""Run the original LongMemEval question-only control through JiuwenSwarm."""
import argparse
import asyncio
import ast
import contextvars
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen
from uuid import uuid4

OUT = Path(__file__).resolve().parent
CACHE = Path.home()/'.cache/mem-jiuwen/benchmarks'
STATE = CACHE/'lme-qa-work'
UPSTREAM = CACHE/'LongMemEval-official'
REV = '9e0b455f4ef0e2ab8f2e582289761153549043fc'
DATAREV = '98d7416c24c778c2fee6e6f3006e7a073259d48f'
DATASHA = 'd6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
MODEL = 'MemTensor/MemT-1.0-Nano'
URL = 'http://127.0.0.1:30000/v1'
SYSTEM = 'Answer the question accurately in one concise sentence.'
audit = contextvars.ContextVar('reader_audit')


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)+'\n'
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(f.name, path)


def jsonl(rows):
    return ''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in rows)


def prepare():
    source = CACHE/'longmemeval-cleaned'/DATAREV/'longmemeval_s_cleaned.json'
    with source.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == DATASHA
    rows = read(source)
    lookup = {r['question_id']:r for r in rows}
    selected = (Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()
    assert len(rows)==len(lookup)==500 and len(set(selected))==len(selected)==24 and set(selected)<=lookup.keys()
    order = selected+[i for i in lookup if i not in selected]
    write(OUT/'questions.json', [{'question_id':i,'question':lookup[i]['question']} for i in order])
    write(OUT/'references.json', {i:{'answer':r['answer'],'type':r['question_type']} for i,r in lookup.items()})
    write(OUT/'protocol.json',dict(data_revision=DATAREV,data_sha256=DATASHA,upstream_revision=REV,
          selected_ids=selected,reader_model=MODEL,reader_system=SYSTEM,reader_temperature=0,reader_max_tokens=500,
          harness='JiuwenSwarmCodeAdapter with a tool-free DeepAgentSpec',memory='fresh conversation ID, stateless MemT chat completion',
          judge_model=MODEL,judge_temperature=0,judge_max_tokens=10,judge_role='local substitute for upstream GPT-4o'))
    for name in ('turns','grades'):(OUT/name).mkdir(exist_ok=True)


async def answer(questions):
    # Keep all Swarm checkpoints/workspace discovery outside personal and benchmark archives.
    STATE.mkdir(exist_ok=True)
    os.environ['JIUWENSWARM_HOME'] = str(STATE/'jiuwen')
    os.chdir(STATE)
    import httpx
    from jiuwenswarm.server.runtime.agent_adapter.interface_code import JiuwenSwarmCodeAdapter
    from jiuwenswarm.runtime.tool_allowlist import install_tool_allowlist
    from openjiuwen.harness.schema.deep_agent_spec import DeepAgentSpec
    workspace = str(STATE/'empty')
    spec = DeepAgentSpec.model_validate(dict(
        model=dict(model_client_config=dict(client_provider='OpenAI',api_key='local',api_base=URL),
                   model_request_config=dict(model=MODEL,temperature=0,max_tokens=500)),
        system_prompt=SYSTEM, prompt_mode='none', workspace=dict(root_path=workspace,language='en'),
        language='en', tools=[], mcps=[], skills=[], rails=[], subagents=[], enable_task_loop=False,
        enable_sys_operation=False, enable_subagent_runtime=False, enable_skill_discovery=False,
        enable_read_image_multimodal=False, auto_create_workspace=False))
    adapter=JiuwenSwarmCodeAdapter()
    await adapter.create_instance(dict(project_dir=workspace,channel_id='baseline'),spec=spec)
    agent=await adapter.ensure_instance()
    install_tool_allowlist(agent.ability_manager,[])
    original_send=httpx.AsyncClient.send

    async def checked_send(client,request,**kwargs):
        state=audit.get()
        body=json.loads(request.content)
        expected=[{'role':'system','content':SYSTEM},{'role':'user','content':state['question']}]
        if (str(request.url)!=URL+'/chat/completions' or body['messages']!=expected
                or body.get('tools') or body.get('stream') or body.get('model')!=MODEL
                or body.get('temperature')!=0 or body.get('max_tokens',body.get('max_completion_tokens'))!=500
                or set(body)-{'model','messages','temperature','max_tokens','max_completion_tokens','stream','tools','top_p','n','stop','stream_options','frequency_penalty','presence_penalty'}):
            raise RuntimeError('Reader isolation or generation configuration mismatch: '+str(list(body)))
        response=await original_send(client,request,**kwargs)
        if response.is_success:
            await response.aread()
            result=response.json()
            if len(result['choices'])!=1:raise RuntimeError('Invalid model response count')
            state['responses'].append(result)
        return response

    httpx.AsyncClient.send=checked_send
    try:
        for n,q in enumerate(questions,1):
            path=OUT/'turns'/(q['question_id']+'.json')
            if path.exists():
                assert read(path)['question']==q['question']
                continue
            sid='lme-nomem-'+uuid4().hex
            state={'question':q['question'],'responses':[]}
            token=audit.set(state)
            started=time.monotonic()
            try:reply=await agent.invoke({'query':q['question'],'conversation_id':sid})
            finally:audit.reset(token)
            if len(state['responses'])!=1:raise ValueError('Expected one successful model response: '+str(reply)[:160])
            wire=state['responses'][0]
            choice=wire['choices'][0]; hypothesis=choice['message'].get('content')
            if not hypothesis or choice['finish_reason'] not in ('stop','length') or choice['message'].get('tool_calls'):
                raise ValueError('Empty, tool, or failed answer from MemT')
            if not isinstance(reply,dict) or reply.get('output','').strip()!=hypothesis.strip():
                raise ValueError('Harness final output disagrees with model response: '+str(reply)[:350])
            write(path,dict(**q,hypothesis=reply['output'].strip(),conversation_id=sid,model=wire['model'],
                  completion_id=wire['id'],finish_reason=choice['finish_reason'],usage=wire['usage'],
                  seconds=round(time.monotonic()-started,3),verified_user_messages=1,verified_tools=0))
            if n%10==0 or n<=2:print(f'Reader saved {n}/{len(questions)}',flush=True)
    finally:httpx.AsyncClient.send=original_send


def grader_prompt():
    # Load only the upstream pure prompt builder. The original evaluator hardcodes its model registry.
    p='src/evaluation/evaluate_qa.py'
    raw=subprocess.check_output(['git','-C',str(UPSTREAM),'show',REV+':'+p])
    tree=ast.parse(raw)
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='get_anscheck_prompt')
    namespace={}
    exec(compile(ast.Module(body=[function],type_ignores=[]),p,'exec'),namespace)
    return namespace[function.name]


def grade(questions):
    refs=read(OUT/'references.json')
    prompt=grader_prompt()
    for n,q in enumerate(questions,1):
        i=q['question_id']; dest=OUT/'grades'/(i+'.json')
        turn=read(OUT/'turns'/(i+'.json'))
        if dest.exists():
            assert read(dest)['hypothesis']==turn['hypothesis']
            continue
        ref=refs[i]
        messages=[dict(role='user',content=prompt(ref['type'],q['question'],ref['answer'],turn['hypothesis'],abstention='_abs' in i))]
        params=dict(model=MODEL,messages=messages,temperature=0,max_tokens=10,n=1)
        request=Request(URL+'/chat/completions',data=json.dumps(params).encode(),headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=120) as response:data=json.load(response)
        verdict=data['choices'][0]['message']['content'].strip()
        if verdict.lower().rstrip('.!') not in ('yes','no'):
            raise ValueError(f'Indeterminate local judgment for {i}: {verdict!r}')
        write(dest,dict(question_id=i,hypothesis=turn['hypothesis'],autoeval_label=dict(model=MODEL,label='yes' in verdict.lower()),
                        raw_judgment=verdict,completion_id=data['id']))
        if n%50==0 or n==len(questions):print(f'Judge saved {n}/{len(questions)}',flush=True)


def aggregate(rows):
    groups={}
    def count(name,entries):
        groups[name]=dict(correct=sum(e['correct'] for e in entries),total=len(entries))
    count('Overall',rows)
    count('Answerable',[e for e in rows if not e['abstention']])
    count('Abstention',[e for e in rows if e['abstention']])
    for t in sorted({r['type'] for r in rows}):count(t,[e for e in rows if e['type']==t])
    return groups


def report(questions):
    protocol=read(OUT/'protocol.json')
    selected=set(protocol['selected_ids'])
    ref=read(OUT/'references.json')
    all_rows=[]; ids=set(); model_calls=set()
    for q in questions:
        i=q['question_id']; t=read(OUT/'turns'/(i+'.json')); g=read(OUT/'grades'/(i+'.json'))
        assert i==g['question_id']==t['question_id'] and t['question']==q['question'] and t['hypothesis']==g['hypothesis']
        assert t['conversation_id'] not in ids and t['completion_id'] not in model_calls and t['verified_tools']==0
        ids.add(t['conversation_id']);model_calls.add(t['completion_id'])
        all_rows.append(dict(**q,**ref[i],hypothesis=t['hypothesis'],correct=g['autoeval_label']['label'],
                             selected=i in selected,abstention='_abs' in i,finish_reason=t['finish_reason']))
    subset=[r for r in all_rows if r['selected']]
    assert len(subset)==24
    full=len(all_rows)==500
    prefix='' if full else 'selected-24-'
    scores=aggregate(all_rows); selected_scores=aggregate(subset)
    cats=sorted({v['type'] for v in ref.values()})
    def macro(groups):
        represented=[groups[c] for c in cats if c in groups]
        return sum(g['correct']/g['total'] for g in represented)/len(represented)
    write(OUT/(prefix+'scores.json'),dict(overall=scores,selected=selected_scores,macro=macro(scores),selected_macro=macro(selected_scores)))
    write(OUT/(prefix+'results.jsonl'),jsonl(all_rows))
    write(OUT/(prefix+'hypotheses.jsonl'),jsonl([{'question_id':r['question_id'],'hypothesis':r['hypothesis']} for r in all_rows]))
    def cell(d):return f"{d['correct']}/{d['total']} ({100*d['correct']/d['total']:.2f}%)" if d['total'] else '—'
    md=['# LongMemEval Small no-memory baseline','',f'{len(all_rows)} questions answered and graded. Overall accuracy was **{cell(scores["Overall"])}**.',
        '', '| Metric | This run | Selected 24 |','|---|---:|---:|']
    empty={'correct':0,'total':0}
    md.extend(f'| {k} | {cell(scores.get(k,empty))} | {cell(selected_scores.get(k,empty))} |'
              for k in ['Overall','Answerable','Abstention',*cats])
    md.extend([f'| Mean accuracy over represented question types | {macro(scores):.2%} | {macro(selected_scores):.2%} |','',
        f"The selected set contains {selected_scores['Abstention']['total']} abstention questions out of {len(subset)}. "
        "The full release contains 30 out of 500. Abstention is a subset of the six question types, so the abstention row overlaps the type rows.",'',
        'The reader was the local MemTensor/MemT-1.0-Nano server, invoked through JiuwenSwarmCodeAdapter and its OpenJiuwen DeepAgent. Each question had a unique conversation ID, zero tools, one user message, and the same system instruction. The runner checked the actual outgoing message list and the returned text on every turn. The question date, histories, previous answers, tensors, Hindsight banks and reference answers were withheld from the reader.',
        '',f'The fixed system instruction was “{SYSTEM}” Temperature was zero, thinking was disabled by the deployed server, and the output limit was 500 tokens. Responses ending at the token limit: {sum(r["finish_reason"]=="length" for r in all_rows)}.',
        '', 'Scoring used a separate stateless request to the same local model with the published LongMemEval task-specific grading prompts. The upstream reference judge is GPT-4o-2024-08-06. Scores here are local self-judgments and may differ under independent grading.',
        '',f'[Per-question answers, references and labels]({prefix}results.jsonl) · [Upstream-format predictions]({prefix}hypotheses.jsonl) · [Protocol](protocol.json) · [Original evaluator](https://github.com/xiaowu0162/LongMemEval/blob/{REV}/src/evaluation/evaluate_qa.py)',''])
    write(OUT/(prefix+'REPORT.md'),'\n'.join(md))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['prepare','answer','grade','report'])
    cli.add_argument('--selected',action='store_true')
    args=cli.parse_args()
    if args.action=='prepare':prepare()
    else:
        questions=read(OUT/'questions.json')
        if args.selected:questions=questions[:24]
        with (OUT/(args.action+'.lock')).open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if args.action=='answer':asyncio.run(answer(questions))
            elif args.action=='grade':grade(questions)
            else:report(questions)
