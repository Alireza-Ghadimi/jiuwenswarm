"""Verify the four-condition experiment and render the per-question comparisons."""
import hashlib
import html
import json
from pathlib import Path
import re
import sys

from compare import ARMS, CONTROL, OUT, baseline, rendered_prompt, selected

sys.path.insert(0, str(OUT.parent))
from job_state import cases, check_pair, folder

LABEL = {
    'tensor': 'MemT tensor only',
    'hindsight': 'Hindsight only',
    'both': 'MemT tensor + Hindsight',
    'none': 'No memory',
}
TYPE = {
    'knowledge-update': 'Knowledge update',
    'temporal-reasoning': 'Temporal reasoning',
    'multi-session': 'Multi-session',
    'single-session-user': 'Single-session user',
}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def verify():
    questions = selected()
    ids = [q['question_id'] for q in questions]
    assert ids == (Path.home() / 'Mem-Jiuwen/test-id.md').read_text().split()
    controls = {r['question_id']: r for r in map(json.loads, (CONTROL/'selected-24-results.jsonl').read_text().splitlines())}
    assert set(ids) == set(controls)
    references = baseline.read(CONTROL/'references.json')
    archives = {r['id']: r for r in cases() if r['stage'] == 1}
    assert set(archives) == set(ids)
    for sub in ['recall', *(f'{arm}/{d}' for arm in ARMS for d in ('turns', 'grades')), 'tensor/native', 'both/native']:
        assert {p.stem for p in (OUT/sub).glob('*.json')} == set(ids), sub

    conversations, requests, sessions, judgments = set(), set(), set(), set()
    rows = []
    for q in questions:
        i = q['question_id']
        source = folder(archives[i])
        tensor, export = check_pair(source, archives[i])
        rec = baseline.read(OUT/'recall'/f'{i}.json')
        assert rec['question_id'] == i and rec['question'] == q['question']
        assert rec['bank'] == export['bank'] and rec['bank_export_sha256'] == export['markdown_sha256']
        assert rec['tensor_sha256'] == tensor['sha256'] and sha(rec['evidence']) == rec['evidence_sha256']
        frozen_ids = set(re.findall(r'^Memory ID: `([0-9a-f-]{36})`$', (source/'hindsight.md').read_text(), re.M))
        assert rec['ids'] and set(rec['ids']) <= frozen_ids
        assert len(frozen_ids) == rec['bank_units'] == export['memories']
        row = dict(**q, type=references[i]['type'], reference=references[i]['answer'], abstention=i.endswith('_abs'),
                   tensor_sha256=rec['tensor_sha256'], bank=rec['bank'], evidence_sha256=rec['evidence_sha256'],
                   retrieved_units=len(rec['ids']), conditions={})
        input_tokens = {}
        for arm in LABEL:
            directory = CONTROL if arm == 'none' else OUT/arm
            turn = baseline.read(directory/'turns'/f'{i}.json')
            grade = baseline.read(directory/'grades'/f'{i}.json')
            prompt = q['question'] if arm == 'none' else rendered_prompt(arm, q, rec)
            verdict = grade['raw_judgment'].lower().rstrip('.!')
            assert grade['question_id'] == turn['question_id'] == i
            assert turn['question'] == prompt and turn['hypothesis'] == grade['hypothesis']
            assert verdict in ('yes', 'no') and grade['autoeval_label']['label'] is (verdict == 'yes')
            assert grade['autoeval_label']['model'] == turn['model'] == baseline.MODEL
            assert turn['verified_user_messages'] == 1 and turn['verified_tools'] == 0
            assert turn['finish_reason'] in ('stop', 'length')
            input_tokens[arm] = turn['usage']['prompt_tokens']
            conversations.add(turn['conversation_id'])
            requests.add(turn['completion_id'])
            judgments.add(grade['completion_id'])
            if arm in ('tensor', 'both'):
                native = baseline.read(directory/'native'/f'{i}.json')
                assert native['restored'] and native['read_enabled'] and not native['memory_updated']
                assert native['tensor_sha256'] == tensor['sha256'] and native['prompt_sha256'] == sha(prompt)
                assert native['answer'].strip() == turn['hypothesis']
                assert (native['request_id'] or native['native_session']) == turn['completion_id']
                sessions.add(native['native_session'])
            if arm == 'none':
                old = controls[i]
                assert old['hypothesis'] == turn['hypothesis'] and old['correct'] == (verdict == 'yes')
                assert old['question'] == prompt and old['answer'] == row['reference']
            row['conditions'][arm] = dict(answer=turn['hypothesis'], correct=verdict == 'yes',
                judgment=grade['raw_judgment'], finish_reason=turn['finish_reason'])
        assert input_tokens['both'] == input_tokens['hindsight']
        assert input_tokens['tensor'] == input_tokens['none']
        rows.append(row)
    assert len(conversations) == len(requests) == len(judgments) == 96 and len(sessions) == 48
    assert requests.isdisjoint(judgments)
    return rows


def hits(rows, arm):
    return sum(r['conditions'][arm]['correct'] for r in rows)


def fraction(rows, arm, percent=False):
    ratio = f'{hits(rows, arm)}/{len(rows)}'
    return f'{ratio} ({hits(rows, arm)/len(rows):.1%})' if percent else ratio


def cell(value):
    return html.escape(str(value), quote=False).replace('|', '&#124;').replace('\n', '<br>')


def case_link(row):
    i = row['question_id']
    return f'[{i}](#case-{i})'


def grade_mark(row, arm):
    return '✓' if row['conditions'][arm]['correct'] else '✗'


def render(rows):
    answerable = [r for r in rows if not r['abstention']]
    abstentions = [r for r in rows if r['abstention']]
    assert len(answerable) == 18 and len(abstentions) == 6 and hits(rows, 'none') == 6
    md = ['# LongMemEval Small · Four memory conditions', '',
          'November 23, 2026 · JiuwenSwarm with MemT-1.0-Nano · 24 selected questions', '',
          '| Memory available to the reader | All 24 | 18 answerable | 6 requiring abstention |',
          '|---|---:|---:|---:|']
    for arm, label in LABEL.items():
        md.append(f'| {label} | **{fraction(rows, arm, True)}** | {fraction(answerable, arm)} | {fraction(abstentions, arm)} |')
    if (OUT/'routed-mem-t/dot-product/REPORT.md').exists():
        md += ['', 'The updated table includes a fifth condition that selects one chat by raw dot product. [Five-condition comparison](routed-mem-t/dot-product/REPORT.md)']
    if (OUT/'tensor-audit'/'AUDIT.md').exists():
        md += ['', 'A follow-up checked the source histories, replayed all four conditions through a single native connection type, and tested an explicit memory instruction with the question date. [Tensor routing and prompt audit](tensor-audit/AUDIT.md)']
    md += ['', '### What changed when the tensor was added to Hindsight?', '']
    gained = [r for r in rows if r['conditions']['both']['correct'] and not r['conditions']['hindsight']['correct']]
    lost = [r for r in rows if not r['conditions']['both']['correct'] and r['conditions']['hindsight']['correct']]
    md.append(f'With identical Hindsight evidence, the combined reader gained credit on {len(gained)} of the questions that Hindsight alone missed '
              f'and lost credit on {len(lost)} that Hindsight alone answered correctly. The other {len(rows)-len(gained)-len(lost)} questions kept the same grade.')
    for changes, description in [(gained, 'Improved'), (lost, 'Regressed')]:
        if changes:
            md += ['', f'{description} on '+', '.join(map(case_link, changes))+'.']
    md += ['', 'For the kitchen gadget question, only the combined reader recalled the Instant Pot. On the rare-items question, both readers listed 57 records, 25 coins, 12 figurines and 5 books. Hindsight alone gave the correct total of 99. The combined reader reported 96. [Kitchen gadget](#case-0977f2af) · [Rare items](#case-e3038f8c)',
           '', '### Accuracy by question type', '',
           '| Question type | Tensor only | Hindsight only | Both | No memory |', '|---|---:|---:|---:|---:|']
    for t in dict.fromkeys(r['type'] for r in rows):
        sub = [r for r in rows if r['type'] == t]
        md.append('| ' + ' | '.join([TYPE[t], *(fraction(sub, arm) for arm in LABEL)])+' |')
    md += ['', 'The six abstention questions are included in their respective question types.',
           '', '## Per-question scores', '',
           '✓ means the judge accepted the answer. ✗ means it rejected the answer. Each case ID links to all four responses and the published reference.', '',
           '| Case | Question | Tensor only | Hindsight only | Both | No memory |', '|---|---|:---:|:---:|:---:|:---:|']
    for r in rows:
        md.append('| '+' | '.join([case_link(r), cell(r['question']), *(grade_mark(r, arm) for arm in LABEL)])+' |')
    md += ['', '## How the comparison was run', '',
           'The cases are the 24 IDs in the saved selection, in their original order. Each condition used a fresh, single-turn JiuwenSwarm conversation on the same local MemT server. The reader had one user message, zero tools, temperature 0, thinking disabled and a 500-token output limit. Its system instruction was “'+baseline.SYSTEM+'” The reader received the original question wording. The separate question date was withheld to match the earlier control, which matters for questions using relative dates.', '',
           '- **MemT tensor only.** JiuwenSwarm sent the question through a native MemT session with a verified copy of that case’s tensor loaded. Tensor reads were enabled and the query committed zero turns.',
           '- **Hindsight only.** The JiuwenSwarm Hindsight provider queried the case’s bank with the original question. It used recall with the medium budget, a configured 4,096-token retrieval budget and zero source-chunk tokens. The reader received the retrieved text followed by the question through the stateless chat endpoint.',
           '- **Both.** The reader received the same Hindsight text and question, byte for byte, through a fresh native session with that case’s tensor loaded. Both Hindsight conditions used a single frozen retrieval per case.',
           '- **No memory.** The answers and grades came from the earlier question-only run on the same 24 IDs. The stored answers, questions and grades were matched against the original records. [Control report](../no-memory-qa/selected-24-REPORT.md)', '',
           'The judge saw the original question, the published reference and one response at a time. Scoring used the original LongMemEval task-specific yes/no prompts in a separate stateless call at temperature 0. The same local MemT model also served as the judge. Independent grading with the benchmark’s GPT-4o judge could change individual labels. These percentages describe this selected sample. [Upstream evaluator](https://github.com/xiaowu0162/LongMemEval/blob/'+baseline.REV+'/src/evaluation/evaluate_qa.py)', '',
           'The verification matched all 24 memory pairs to their archive hashes, checked each retrieved memory ID against the case’s export, and confirmed 48 distinct read-enabled native sessions across the two tensor conditions. For every question, enabling tensor reads preserved the reported prompt token count within each pair of conditions. Of the 96 responses, '+str(sum(x['finish_reason']=='length' for r in rows for x in r['conditions'].values()))+' reached the output limit. [Saved memories](../selected-small-24/README.md) · [Retrieval records](recall/) · [Machine-readable results](results.jsonl)', '',
           '## Answers and references', '']
    for r in rows:
        task = 'abstention expected' if r['abstention'] else 'answerable'
        md += [f"### Case {r['question_id']}", '', f"{TYPE[r['type']]} · {task}", '',
               '**Question**  ', cell(r['question']), '', '**Published reference**  ', cell(r['reference']), '',
               '| Memory available | Response | Grade |', '|---|---|:---:|']
        for arm, label in LABEL.items():
            md.append(f"| {label} | {cell(r['conditions'][arm]['answer'])} | {grade_mark(r, arm)} |")
        md.append('')
    return '\n'.join(md)


if __name__ == '__main__':
    verified = verify()
    report = render(verified)
    baseline.write(OUT/'results.jsonl', baseline.jsonl(verified))
    baseline.write(OUT/'REPORT.md', report)
    for condition in LABEL:
        print(f'{LABEL[condition]}: {fraction(verified, condition, True)}')
