"""Score changed replies and publish the evidence for the routing audit."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

AUDIT = Path(__file__).resolve().parent
QA = AUDIT.parent
sys.path.insert(0, str(QA))
from compare import CONTROL, baseline
from native_reader import sha, ARCHIVE
from report import LABEL, cell, verify

PAPER = 'https://arxiv.org/html/2610.26825v4#A4.SS3'
CUE = 'Answer the question based on the relevant chat history stored in your memory.'


def judge(row, text, path, rubric):
    if path.exists():
        cached = baseline.read(path)
        assert cached['answer'] == text
        return cached['correct']
    prompt = rubric(row['type'], row['question'], row['reference'], text, abstention=row['abstention'])
    payload = dict(model=baseline.MODEL, messages=[dict(role='user', content=prompt)], temperature=0, max_tokens=10, n=1)
    request = Request(baseline.URL+'/chat/completions', data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    with urlopen(request, timeout=120) as response:
        res = json.load(response)
    verdict = res['choices'][0]['message']['content'].strip()
    assert verdict.lower().rstrip('.!') in ('yes','no'), verdict
    valid = verdict.lower().startswith('yes')
    baseline.write(path, dict(question_id=row['question_id'], answer=text, raw_judgment=verdict,
                              correct=valid, judge=baseline.MODEL, request=res['id']))
    return valid


def main():
    rows = verify()
    provenance = {r['question_id']:r for r in baseline.read(AUDIT/'provenance.json')}
    rubric = baseline.grader_prompt()
    (AUDIT/'grades').mkdir(exist_ok=True)
    sids = set()
    audit = []
    swaps = []
    for row in rows:
        i = row['question_id']
        case = provenance[i]
        info = {}
        pairs = {('dated',False):set(), ('dated',True):set(), ('replay',False):set(), ('replay',True):set()}
        retrieved = baseline.read(QA/'recall'/f'{i}.json')['evidence']
        for arm in LABEL:
            text = arm in ('hindsight','both')
            read = arm in ('tensor','both')
            inp = ('both' if text else 'tensor')+'.'+('on' if read else 'off')
            orig = row['conditions'][arm]
            replay = baseline.read(AUDIT/'replays'/f'{i}.{inp}.json')
            dated = baseline.read(AUDIT/'dated'/f'{i}.{arm}.json')
            heading = CUE + ('\n\n'+retrieved if text else '')
            new_prompt = heading+f"\n\nCurrent Date: {case['question_date']}\nQuestion: {row['question']}\nAnswer:"
            old_prompt = retrieved+'\n\nQuestion: '+row['question'] if text else row['question']
            for family, attempt, prompt in [('dated',dated,new_prompt), ('replay',replay,old_prompt)]:
                assert attempt['session'] not in sids
                sids.add(attempt['session'])
                assert attempt['loaded'] and attempt['committed_turns'] == 0
                assert attempt['tensor_case'] == attempt['question_id'] == i and attempt['tensor_sha256'] == case['tensor_sha256']
                assert attempt['read_enabled'] is read and attempt['post_read_enabled'] is read
                assert attempt['prompt_sha256'] == hashlib.sha256(prompt.encode()).hexdigest()
                pairs[family,text].add(attempt['input_ids_sha256'])
            exact = orig['answer'] == replay['answer']
            assert replay['matches_benchmark_text'] is exact
            replay_ok = orig['correct'] if exact else judge(row, replay['answer'], AUDIT/'grades'/f'{i}.{arm}.replay.json', rubric)
            dated_ok = judge(row, dated['answer'], AUDIT/'grades'/f'{i}.{arm}.dated.json', rubric)
            info[arm] = dict(original=orig['correct'], replay_exact=exact, replay=replay_ok, dated=dated_ok,
                             dated_answer=dated['answer'])
        swapfile = AUDIT/'replays'/f'{i}.tensor.swap.json'
        if swapfile.exists():
            wrong = baseline.read(swapfile)
            assert wrong['tensor_case'] != i and wrong['read_enabled'] and not wrong['committed_turns']
            assert wrong['tensor_sha256'] == provenance[wrong['tensor_case']]['tensor_sha256']
            assert wrong['session'] not in sids
            sids.add(wrong['session'])
            assert wrong['input_ids_sha256'] in pairs['replay',False]
            wrong_grade = judge(row, wrong['answer'], AUDIT/'grades'/f'{i}.swap.json', rubric)
            swaps.append(dict(question_id=i, reference=row['reference'], wrong_tensor=wrong['tensor_case'],
                              wrong_answer=wrong['answer'], wrong_correct=wrong_grade))
        assert all(len(x)==1 for x in pairs.values())
        assert sha(ARCHIVE/i/'memt.safetensors') == case['tensor_sha256']
        audit.append(dict(question_id=i, question=row['question'], abstention=row['abstention'],
                          reference=row['reference'], type=row['type'], conditions=info))
    assert len(sids) == 195 and len(audit) == 24 and len(swaps) == 3
    baseline.write(AUDIT/'comparison.json', audit)
    baseline.write(AUDIT/'swaps.json', swaps)
    matches = sum(c['replay_exact'] for r in audit for c in r['conditions'].values())
    tokens = [x['document_tokens'] for x in provenance.values()]
    md = ['# MemT tensor routing and query audit', '',
          f'The 24 question IDs matched 24 distinct tensor files. A same-server replay reproduced {matches}/96 original responses word for word. Each on/off pair received identical input token IDs in a fresh native session. The server acknowledged the tensor import and confirmed the read setting before and after each answer. Across the replays, prompt tests and three swapped-tensor controls, the 195 queries committed zero turns.', '',
          '## Scores', '', '| Memory available | Original JiuwenSwarm | Native replay | Native with memory cue and date | Answerable with cue and date | Abstentions with cue and date |',
          '|---|---:|---:|---:|---:|---:|']
    for arm, title in LABEL.items():
        def total(field, test):
            return sum(r['conditions'][arm][field] for r in audit if test(r))
        any_row = lambda r: True
        md.append(f"| {title} | {total('original', any_row)}/24 | {total('replay', any_row)}/24 | {total('dated', any_row)}/24 | {total('dated', lambda r:not r['abstention'])}/18 | {total('dated', lambda r:r['abstention'])}/6 |")
    md += ['', '| Effect of enabling the tensor | Prompt | Gained credit | Lost credit | Same grade |',
           '|---|---|---:|---:|---:|']
    for base, enabled, desc in [('none','tensor','Question alone'), ('hindsight','both','With Hindsight evidence')]:
        for field, prompt_label in [('original','Original'), ('dated','Memory cue and date')]:
            before = [r['conditions'][base][field] for r in audit]
            after = [r['conditions'][enabled][field] for r in audit]
            improved = sum(a and not b for b, a in zip(before, after))
            lost = sum(b and not a for b, a in zip(before, after))
            md.append(f'| {desc} | {prompt_label} | {improved} | {lost} | {len(audit)-improved-lost} |')
    md += ['', 'The native replay removed the chat-endpoint difference from the original comparison. Both members of each pair loaded the correct snapshot, then explicitly enabled or disabled reads. The replay started at the native client with the exact user and system messages captured at the JiuwenSwarm boundary. The protocol hashed the outgoing token IDs and checked the selected session against the server’s completion ID.',
           '', 'The alternate prompt explicitly asked the reader to use stored conversation history and supplied the dataset’s question date, followed by the question and an answer cue. All four conditions received the same wording, with the identical frozen retrieval added in both Hindsight conditions. The original fixed system instruction and decoding settings stayed in use. This measures the change in framing and date together. Scores use the same local MemT judge with the LongMemEval rubric. [MemT evaluation protocol, Appendix D.3.1]('+PAPER+')', '',
           'Scores count accepted responses under the published rubric. For the Seattle festival question, the dated tensor-only answer was five months against a four-month reference. It earned credit under the temporal rubric’s off-by-one allowance. [Judge receipt](grades/gpt4_6dc9b45b.tensor.dated.json)', '',
           '## Does the identity of the tensor matter?', '',
           'These three probes were chosen after the initial benchmark because the tensor-only model answered them correctly. They test wiring. The same bare question was asked with the correct tensor enabled, the correct tensor disabled and a different case’s tensor enabled.',
           '', '| Case | Correct tensor enabled | Correct tensor disabled | Other tensor enabled |',
           '|---|---|---|---|']
    for r in swaps:
        i = r['question_id']
        matched = [baseline.read(AUDIT/'replays'/f'{i}.tensor.{mode}.json')['answer'] for mode in ['on','off']]
        md.append('| '+' | '.join(map(cell, [i, *matched, r['wrong_answer']]))+' |')
    ndays = sum(any(a[:10]!=b[:10] for _,a,b in r['date_reversals']) for r in provenance.values())
    assert ndays == 0
    md += ['', '## History and memory provenance', '',
           f"The audit rebuilt all {sum(r['source_sessions'] for r in provenance.values()):,} source sessions from the pinned Small dataset. The bytes matched the archived writer inputs in the dataset’s order. Each question’s raw text matched its original JiuwenSwarm turn. The bytes of the loaded tensor matched its case’s ingestion receipt and both original native reader receipts. The archives contain {min(tokens):,}–{max(tokens):,} input tokens each. The writer fed each dated session to MemT as a document containing labeled user and assistant turns. This tests that document-ingestion setup. Interactive turn-by-turn ingestion is a different experiment.", '',
           f"The writer followed the dataset’s calendar-day order. Within some days, {sum(bool(r['date_reversals']) for r in provenance.values())} cases had adjacent sessions whose times of day went backwards. This audit reused the frozen files and therefore does not test the effect of reordering those sessions.",
           '', '## What the original errors look like', '',
           'The rare-items question has a reference answer of 99. With Hindsight text, the reader listed 57 records, 25 coins, 12 figurines and 5 books. With tensor reads disabled it answered 99. With reads enabled it listed the same components but answered 96. The error is visible in the response itself. It does not require trusting a judge to interpret a paraphrase.',
           '', 'The poster question asks for a university connected to an undergraduate project. Hindsight retrieved a thesis poster and a conference the user attended at Harvard. The Hindsight-only reader distinguished those events and abstained. With the tensor enabled, the reader answered Harvard. Four of the eight regressions on the original Hindsight comparison were questions designed to require abstention. [Original responses](../REPORT.md#case-a96c20ee_abs)',
           '', 'The 5K question shows the opposite pattern. The history records an earlier personal best of 27:12 and later mentions 25:50. Hindsight retrieved both times and its answer used the older one. The tensor-only reader supplied 25:50. [Retrieved evidence](../recall/6a1eabeb.json) · [Original responses](../REPORT.md#case-6a1eabeb)',
           '', '## Per-case grades with the memory cue and date', '',
           '| ID | Published reference | Tensor only | Hindsight only | Both | No memory |', '|---|---|---|---|---|---|']
    for r in audit:
        answers = [('✓ ' if c['dated'] else '✗ ')+cell(c['dated_answer']) for c in r['conditions'].values()]
        md.append('| '+' | '.join([r['question_id'], cell(r['reference']), *answers])+' |')
    md += ['', '[Original 24 questions and 96 answers](../REPORT.md) · [Source and tensor checks](provenance.json) · [Native replay receipts](replays/) · [Dated-prompt receipts](dated/) · [Judge responses](grades/) · [Machine-readable comparison](comparison.json)', '']
    baseline.write(AUDIT/'AUDIT.md', '\n'.join(md))
    print('\n'.join(md[:12]))


if __name__ == '__main__':
    main()
