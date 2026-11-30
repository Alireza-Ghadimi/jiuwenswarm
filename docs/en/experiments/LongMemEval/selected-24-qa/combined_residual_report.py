"""Verify the combined reader against both frozen inputs and publish the memory-method comparison."""
from pathlib import Path
import json
import hashlib
from compare import COMBINED, TOP_TWO, TOP_THREE, TOP_TWO_HINDSIGHT, output_dir
from report import LABEL, cell, fraction, sha

dst=output_dir(COMBINED)
single=output_dir('ten-control-routed')
rows=[json.loads(line) for line in (single/'results.jsonl').read_text().splitlines()]
ids=[r['question_id'] for r in rows]
assert ids==(Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()
for directory in ('turns','native','grades'):
    assert {p.stem for p in (dst/directory).glob('*.json')}==set(ids)
def load(path):
    return json.loads(path.read_text())
sessions=set()
conversations=set()
for row in rows:
    i=row['question_id']
    native,turn,grade=[load(dst/k/f'{i}.json') for k in ('native','turns','grades')]
    earlier=load(single/'native'/f'{i}.json')
    evidence_turn=load(Path(__file__).parent/'hindsight/turns'/f'{i}.json')
    assert native['ranking']==earlier['ranking']
    assert native['restored'] and native['read_enabled'] and not native['memory_updated']
    assert native['tensor_sha256']==earlier['tensor_sha256']==row['residual_route']['tensor_sha256']
    assert native['prompt_sha256']==sha(evidence_turn['question']) and turn['question']==evidence_turn['question']
    assert grade['question_id']==turn['question_id']==i and turn['completion_id']==native['request_id']
    assert turn['verified_user_messages']==1 and turn['verified_tools']==0
    assert native['answer'].strip()==turn['hypothesis']==grade['hypothesis']
    assert native['native_session']!=earlier['native_session']
    sessions.add(native['native_session'])
    conversations.add(turn['conversation_id'])
    correct=grade['autoeval_label']['label']
    assert correct is (grade['raw_judgment'].lower().rstrip('.!')=='yes')
    row['conditions'][COMBINED]=dict(answer=turn['hypothesis'],correct=correct)
assert len(sessions)==len(conversations)==24
labels={**LABEL,'routed-mem-t':'Routed MemT (raw dot product)','ten-control-routed':'MemT-10CRD',COMBINED:'MemT-10CRD + Hindsight'}
averages=[(TOP_THREE,3,'top_three'),(TOP_TWO,2,'top_two'),(TOP_TWO_HINDSIGHT,2,'top_two')]
for arm,count,field in averages:
    directory_path=output_dir(arm)
    tensor_dir=output_dir(TOP_TWO) if arm==TOP_TWO_HINDSIGHT else directory_path
    for directory in ('turns','native','grades'):
        assert {p.stem for p in (directory_path/directory).glob('*.json')} == set(ids)
    top_sessions=set()
    top_conversations=set()
    for row in rows:
        i=row['question_id']
        native,turn,grade=[load(directory_path/k/f'{i}.json') for k in ('native','turns','grades')]
        assert native['ranking']==load(single/'native'/f'{i}.json')['ranking']
        assert native['source_weights']==[1/count]*count
        assert native['tensor_sha256']==native['mean_sha256']==hashlib.sha256((tensor_dir/'tensors'/f'{i}.safetensors').read_bytes()).hexdigest()
        assert native['restored'] and native['read_enabled'] and not native['memory_updated']
        expected_prompt=row['question']
        if arm==TOP_TWO_HINDSIGHT:
            expected_prompt=load(Path(__file__).parent/'hindsight/turns'/f'{i}.json')['question']
            assert native['mean_sha256']==load(tensor_dir/'native'/f'{i}.json')['mean_sha256']
        assert native['prompt_sha256']==sha(expected_prompt) and turn['question']==expected_prompt
        assert grade['question_id']==turn['question_id']==i and turn['completion_id']==native['request_id']
        assert turn['verified_user_messages']==1 and turn['verified_tools']==0
        assert native['answer'].strip()==turn['hypothesis']==grade['hypothesis']
        correct=grade['autoeval_label']['label']
        assert correct is (grade['raw_judgment'].lower().rstrip('.!')=='yes')
        top_sessions.add(native['native_session'])
        top_conversations.add(turn['conversation_id'])
        row['conditions'][arm]=dict(answer=turn['hypothesis'],correct=correct)
        row[field]=[s['chat_id'] for s in native['ranking'][:count]]
    assert len(top_sessions)==len(top_conversations)==24 and top_sessions.isdisjoint(sessions)
    sessions.update(top_sessions)
    labels[arm]=f'MemT-10CRD-{count}' + (' + Hindsight' if arm==TOP_TWO_HINDSIGHT else '')
yes=[r for r in rows if not r['abstention']]
abstain=[r for r in rows if r['abstention']]
lines=['# Memory methods on 24 LongMemEval Small questions','','| Memory method | All 24 | 18 answerable | 6 requiring abstention |','|---|---:|---:|---:|']
for a,title in labels.items():
    lines.append(f'| {title} | {fraction(rows,a,True)} | {fraction(yes,a)} | {fraction(abstain,a)} |')
lines+=['','MemT-10CRD uses ten-control residual dot-product routing. All 24 single-session combined answers were generated in fresh JiuwenSwarm conversations using the original selected session tensor with writes disabled and the exact Hindsight-only user prompt, including archived evidence. Temperature was zero, the output limit was 500 tokens, and the same local judge applied the original LongMemEval rubric. MemT-10CRD-2 and MemT-10CRD-3 each answered all 24 questions in fresh JiuwenSwarm conversations using an equal-weight element-wise mean of the top two or three original chat tensors respectively, the bare question and no Hindsight. The MemT-10CRD-2 + Hindsight run loaded the same saved top-two tensors and sent the exact prompts used in the Hindsight-only condition. All earlier scores reuse their saved grades.','','## Case results','','| Case | Session | Question | '+ ' | '.join(labels.values())+' |','|---|---|---|'+'---|'*len(labels)]
for r in rows:
    lines.append('| '+' | '.join([r['question_id'],r['residual_route']['chat_id'],cell(r['question']),*['✓' if r['conditions'][a]['correct'] else '✗' for a in labels]])+' |')
lines+=['','## Answers from the combined reader','','| Case | Reference | Answer |','|---|---|---|']
for r in rows:
    lines.append('| '+' | '.join([r['question_id'],cell(r['reference']),cell(r['conditions'][COMBINED]['answer'])])+' |')
for arm,count,field in averages:
    lines+=['',f'## {labels[arm]} answers','','| Case | Sessions in ranked order | Reference | Answer |','|---|---|---|---|']
    for r in rows:
        lines.append('| '+' | '.join([r['question_id'],', '.join(r[field]),cell(r['reference']),cell(r['conditions'][arm]['answer'])])+' |')
lines+=['','[Top-three tensors](../qa-top-three/tensors/) · [Top-three turns](../qa-top-three/turns/) · [Top-three grades](../qa-top-three/grades/)','','[Top-two tensors](../qa-top-two/tensors/) · [Top-two turns](../qa-top-two/turns/) · [Top-two grades](../qa-top-two/grades/) · [Top-two + Hindsight turns](../qa-top-two-hindsight/turns/) · [Top-two + Hindsight grades](../qa-top-two-hindsight/grades/) · [Ten-condition results](results.jsonl) · [Agent turns](turns/) · [Tensor load receipts](native/) · [Grader verdicts](grades/)']
(dst/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
(dst/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines[:11]))
for r in rows:
    if r['question_id']=='a3332713' or r['conditions']['hindsight']['correct']!=r['conditions'][COMBINED]['correct']:
        print(r['question_id'],r['conditions']['hindsight']['correct'],r['conditions'][COMBINED],r['reference'])
