"""Join the archived five-arm comparison with verified ten-control QA receipts."""
import json
from pathlib import Path
from report import LABEL, cell, fraction, sha

root=Path(__file__).resolve().parent/'routed-mem-t'
dest=root/'ten-control/qa'
def read(path):
    return json.loads(path.read_text())
rows=[json.loads(line) for line in (root/'dot-product/results.jsonl').read_text().splitlines()]
routes={r['case']:r for r in read(root/'ten-control/results.json')['cases']}
ids=[r['question_id'] for r in rows]
assert ids==(Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()
sessions=set()
arm='ten-control-routed'
labels={**LABEL,'routed-mem-t':'Routed MemT (raw dot product)',arm:'MemT-10CRD'}
for name in ('native','turns','grades'):
    assert {p.stem for p in (dest/name).glob('*.json')}==set(ids)
for r in rows:
    i=r['question_id']
    route=routes[i]['routing']['residual_dot']
    native,turn,grade=[read(dest/name/(i+'.json')) for name in ('native','turns','grades')]
    win=native['ranking'][0]
    assert native['metric']=='ten_control_residual_dot' and win['chat_id']==route['selected']
    assert native['restored'] and native['read_enabled'] and not native['memory_updated']
    assert native['tensor_sha256']==win['tensor_sha256'] and native['prompt_sha256']==sha(r['question'])
    assert turn['verified_user_messages']==1 and turn['verified_tools']==0 and native['request_id']==turn['completion_id']
    assert i==grade['question_id']==turn['question_id'] and turn['question']==r['question']
    assert grade['hypothesis']==turn['hypothesis']==native['answer'].strip()
    assert native['native_session'] not in sessions
    sessions.add(native['native_session'])
    correct=grade['autoeval_label']['label']
    assert correct is (grade['raw_judgment'].lower().rstrip('.!')=='yes')
    r['conditions'][arm]=dict(answer=turn['hypothesis'],correct=correct)
    r['residual_route']=dict(**win,annotated_first=1 in route['ranks'].values())
yes=[r for r in rows if not r['abstention']]
abstain=[r for r in rows if r['abstention']]
lines=['# Memory methods on 24 LongMemEval questions','','| Memory method | All 24 | 18 answerable | 6 requiring abstention |','|---|---:|---:|---:|']
for a,l in labels.items():
    lines.append(f'| {l} | {fraction(rows,a,True)} | {fraction(yes,a)} | {fraction(abstain,a)} |')
lines+=['','The ten-control row uses 24 newly generated and graded JiuwenSwarm answers. The other five rows use their archived answers and grades. Each new reader loaded the original tensor of the session with the highest residual dot product and received the original benchmark question. The system instruction, temperature zero, 500-token output limit, and local MemT judge with the LongMemEval rubric matched the earlier run. Each turn used a fresh session with memory reads enabled, writes disabled and zero tools.','','## Per-question grades','','| Case | Question | Tensor | Hindsight | Both | None | Raw routed | Residual routed | Residual session |','|---|---|---|---|---|---|---|---|---|']
for r in rows:
    lines.append('| '+' | '.join([r['question_id'],cell(r['question']),*['✓' if r['conditions'][a]['correct'] else '✗' for a in labels],r['residual_route']['chat_id']])+' |')
lines+=['','## Residual-routed answers','','| Case | Reference | Answer |','|---|---|---|']
for r in rows:
    lines.append('| '+' | '.join([r['question_id'],cell(r['reference']),cell(r['conditions'][arm]['answer'])])+' |')
lines+=['','[Six-condition records](results.jsonl) · [Load receipts](native/) · [Grader verdicts](grades/) · [Routing experiment](../REPORT.md)']
(dest/'REPORT.md').write_text('\n'.join(lines)+'\n')
(dest/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
print('\n'.join(lines[:10]))
for r in rows:
    if r['conditions'][arm]['correct']!=r['conditions']['routed-mem-t']['correct'] or r['question_id']=='a3332713':
        print(r['question_id'],r['conditions'][arm],r['reference'])
