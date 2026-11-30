"""Validate the dot-product run against the frozen archive and publish the five-way comparison."""
import csv
import math
from collections import defaultdict

from compare import OUT, baseline, output_dir
from report import LABEL, cell, fraction, sha, verify

ROUTED = 'routed-mem-t'
DEST = output_dir(ROUTED)
LABELS = {**LABEL, ROUTED: 'Routed MemT (raw dot product)'}


def collect():
    rows = verify()
    index = defaultdict(dict)
    with (OUT.parent/'selected-24-chat-tensors/index.csv').open() as stream:
        for chat in csv.DictReader(stream):
            assert chat['state'] == 'verified'
            index[chat['case_id']][chat['chat_id']] = chat
    provenance = {r['question_id']: r for r in baseline.read(OUT/'tensor-audit/provenance.json')}
    sessions = set()
    for row in rows:
        i = row['question_id']
        native, turn, grade = [baseline.read(DEST/k/(i+'.json')) for k in ('native','turns','grades')]
        ranking = native['ranking']
        assert native['metric'] == 'dot_product' and native['restored'] and native['read_enabled'] and not native['memory_updated']
        assert native['native_session'] not in sessions
        sessions.add(native['native_session'])
        assert ranking == sorted(ranking, key=lambda r: (-r['dot_product'],r['chat_id']))
        assert len(ranking) == len(index[i]) == len({c['chat_id'] for c in ranking})
        for chat in ranking:
            raw = index[i][chat['chat_id']]
            assert all(chat[k] == raw[k] for k in ('source_session_id','tensor_path','tensor_sha256'))
            assert math.isfinite(chat['dot_product'])
        selected = ranking[0]
        assert native['tensor_sha256'] == selected['tensor_sha256']
        assert native['prompt_sha256'] == sha(row['question']) and turn['question'] == row['question']
        assert turn['completion_id'] == native['request_id']
        assert turn['verified_user_messages'] == 1 and turn['verified_tools'] == 0
        assert turn['hypothesis'] == grade['hypothesis'] == native['answer'].strip()
        assert turn['question_id'] == grade['question_id'] == i
        correct = grade['autoeval_label']['label']
        assert correct is (grade['raw_judgment'].lower().rstrip('.!')=='yes')
        row['conditions'][ROUTED] = dict(answer=turn['hypothesis'],correct=correct)
        row['routing'] = dict(**selected, candidates=len(ranking),
            annotated_hits=[dict(chat_id=c['chat_id'],rank=n) for n,c in enumerate(ranking,1)
                            if c['source_session_id'] in provenance[i]['supporting_session_ids']])
    assert sum(r['routing']['candidates'] for r in rows)==1123
    return rows


def publish(rows):
    yes = [r for r in rows if not r['abstention']]
    abstain = [r for r in rows if r['abstention']]
    supported = sum(any(hit['rank']==1 for hit in r['routing']['annotated_hits']) for r in yes)
    lines = ['# LongMemEval Small · Dot-product routing on 24 questions','',
             '| Memory available to the reader | All 24 | 18 answerable | 6 requiring abstention |',
             '|---|---:|---:|---:|']
    for arm,title in LABELS.items():
        lines.append(f'| {title} | {fraction(rows,arm,True)} | {fraction(yes,arm)} | {fraction(abstain,arm)} |')
    lines += ['', 'The first four rows reuse the original benchmark answers and grades. For the fifth, each bare question was digested into a fresh MemT state. All saved chat tensors belonging to that case were scored by the sum of their element-wise products with the question state across all 10 memory layers. The highest raw dot product won, with chat ID breaking exact ties. A fresh JiuwenSwarm conversation asked the same question with only that chat tensor loaded and writes disabled.',
              '', f'The router scored 1,123 candidate chats across the 24 cases. On {supported} of the 18 answerable cases it selected a chat annotated as supporting the reference. That retrieval count is distinct from answer accuracy. A single selected chat can also contain only part of the evidence for a multi-session question.',
              '', 'All five rows use MemT-1.0-Nano and the original single-sentence instruction, temperature zero and a 500-token response limit. The question date was withheld throughout. Grading used the original LongMemEval rubric with the same local model as judge. These results describe the selected 24 questions.',
              '', '## Per-question comparison','',
              '| Case | Question | Tensor only | Hindsight only | Both | No memory | Routed | Selected chat |',
              '|---|---|:---:|:---:|:---:|:---:|:---:|---|']
    for r in rows:
        marks = ['✓' if r['conditions'][a]['correct'] else '✗' for a in LABELS]
        lines.append('| '+' | '.join([r['question_id'],cell(r['question']),*marks,r['routing']['chat_id']])+' |')
    lines += ['', '## Routed answers and references','',
              '| Case | Winner and raw dot product | Published reference | Routed answer |',
              '|---|---|---|---|']
    for r in rows:
        win = r['routing']
        lines.append(f"| {r['question_id']} | {win['chat_id']} · {win['dot_product']:,.2f} | {cell(r['reference'])} | {cell(r['conditions'][ROUTED]['answer'])} |")
    lines += ['', '[Full rankings and load receipts](native/) · [All five conditions as JSONL](results.jsonl) · [Original report](../../REPORT.md)', '']
    baseline.write(DEST/'results.jsonl',baseline.jsonl(rows))
    baseline.write(DEST/'REPORT.md','\n'.join(lines))


if __name__=='__main__':
    publish(collect())
