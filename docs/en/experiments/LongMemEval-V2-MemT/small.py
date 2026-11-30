"""Native, text-only LongMemEval-V2 Small experiment for the local GB10."""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import uuid

RUNTIME = Path.home() / '.cache/mem-jiuwen'
DATA = RUNTIME / 'benchmarks/lme-v2-data'
UPSTREAM = RUNTIME / 'benchmarks/LongMemEval-V2'
WORK = RUNTIME / 'benchmarks/lme-v2-native-small-v1'
STATE = RUNTIME / 'state'
DOMAIN = ('web', 'enterprise')
PINS = {
    'questions.jsonl': '0a3ae5ebea938c24d7800e1e0b0828e08ae1646f939a53853b2b8cdc08e292b7',
    'trajectories.jsonl': '363cec9a8e87aa8d9101ce4e600aadbf7031d674056ebe4f969e8424abc5f3c6',
    'haystacks/lme_v2_small.json': '9b5301defb23a088a5f06e45ff8d5f35e569d78305a66d492046a9fff9b46593',
}
PROMPT = ('Answer the question about the customized environment from the available memory. '
          'Give the answer inside \\boxed{}. If you do not know, return \\boxed{UNKNOWN}. '
          'If the question has a false premise, explain the flaw inside the box.')
MAX_ANSWER_TOKENS = 512


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    temp = path.with_name(path.name + '-' + uuid.uuid4().hex + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


@contextmanager
def lock(path):
    with path.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare():
    for name, expected in PINS.items():
        if sha(DATA / name) != expected:
            raise ValueError('Unexpected data release for ' + name)
    qs = [json.loads(line) for line in (DATA / 'questions.jsonl').read_text().splitlines()]
    mapping = read(DATA / 'haystacks/lme_v2_small.json')
    assert set(mapping) == {q['id'] for q in qs}
    selected = {tid for ids in mapping.values() for tid in ids}
    offsets = {}
    with (DATA / 'trajectories.jsonl').open('rb') as stream:
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line:
                break
            t = json.loads(line)
            if t['id'] in selected:
                assert t['id'] not in offsets
                offsets[t['id']] = (offset, t['domain'])
    for domain in DOMAIN:
        domain_qs = [q for q in qs if q['domain'] == domain]
        ids, = {tuple(mapping[q['id']]) for q in domain_qs}
        assert len(ids) == len(set(ids)) == 100 and all(offsets[i][1] == domain for i in ids)
        folder = WORK / domain
        folder.mkdir(exist_ok=True)
        write(folder / 'history.json', [[i, offsets[i][0]] for i in ids])
        write(folder / 'blind-questions.json', [
            {'id': q['id'], 'text': q['question']} for q in domain_qs if not q['image']
        ])
        print(domain, len(ids), 'trajectories;', len(domain_qs), 'questions;',
              sum(bool(q['image']) for q in domain_qs), 'image questions excluded')


def model():
    from memt_sglang.client import NativeClient, load_chat_format
    from transformers import AutoTokenizer
    cp = str(RUNTIME / 'checkpoint')
    tok = AutoTokenizer.from_pretrained(cp, local_files_only=True, trust_remote_code=False)
    fmt, parser = load_chat_format(cp, tokenizer=tok, chat_template_kwargs={'enable_thinking': False})
    return NativeClient('http://127.0.0.1:30000'), fmt, parser


def build(domain, stop):
    from memt_sglang.client import MemTSession
    from probe import history_text
    folder = WORK / domain
    entries = read(folder / 'history.json')
    path = folder / 'build.json'
    with lock(folder / 'build.lock'):
        progress = read(path) if path.exists() else {'count': 0, 'tokens': 0, 'ingest_seconds': 0.0}
        if progress['count'] >= stop:
            print('Already built', progress['count']); return
        client, fmt, parser = model()
        with MemTSession(client, fmt, parser) as writer, (DATA / 'trajectories.jsonl').open('rb') as stream:
            if progress['count']:
                assert sha(STATE / progress['snapshot']) == progress['sha256']
                assert writer.load_state(progress['snapshot'])['has_memory']
            for i in range(progress['count'], stop):
                tid, offset = entries[i]
                stream.seek(offset)
                t = json.loads(stream.readline())
                assert t['id'] == tid and t['domain'] == domain
                doc = history_text(t, t['states']) + '\n' + json.dumps({'outcome': t['outcome']})
                tokens = len(fmt.document(doc, has_memory=bool(i)))
                start = time.monotonic()
                writer.ingest(doc)
                progress['ingest_seconds'] += time.monotonic() - start
                progress['tokens'] += tokens
                progress['count'] = i + 1
                if (i+1) % 10 == 0 or i+1 == stop:
                    name = f'lme-v2-small-{domain}-{i+1}-{uuid.uuid4().hex[:12]}.safetensors'
                    receipt = writer.save_state(name)
                    assert receipt['path'] == name and receipt['publication'] == 'published'
                    progress.update(snapshot=name, sha256=sha(STATE / name))
                    write(path, progress)
                    print(json.dumps(progress), flush=True)


def answer(domain, arm, limit):
    from memt_sglang.client import MemTSession
    folder = WORK / domain
    questions = read(folder / 'blind-questions.json')
    snapshot = None
    identity = 'empty'
    if arm == 'memory':
        status = read(folder / 'build.json')
        if status['count'] != 100:
            raise ValueError('The entire ordered Small history must be built before answering questions.')
        snapshot = status['snapshot']
        identity = status['sha256']
        assert sha(STATE / snapshot) == identity
    client, fmt, parser = model()
    path = folder / f'answers-{arm}.json'
    with lock(folder / f'answers-{arm}.lock'):
        saved = read(path) if path.exists() else {'state': identity, 'rows': {}}
        assert saved['state'] == identity
        for q in questions[:limit]:
            if q['id'] in saved['rows']: continue
            start = time.monotonic()
            with MemTSession(client, fmt, parser, system_prompt=PROMPT) as session:
                if snapshot: assert session.load_state(snapshot)['has_memory']
                assert not session.tools and not session.messages
                ready = time.monotonic()
                res = session.chat(q['text'], enable_memory=False, enable_thinking=False, return_dict=True,
                                   max_new_tokens=MAX_ANSWER_TOKENS, sampling={'temperature': 0})
                elapsed = time.monotonic() - ready
                assert not res['memory_updated']
            saved['rows'][q['id']] = dict(answer=res['answer'], completed=res['turn_completed'],
                                          finish=res['finish_reason'], setup_and_restore_s=ready-start,
                                          generation_s=elapsed, input_tokens=res['input_tokens'])
            write(path, saved)
        print(domain, arm, len(saved['rows']), 'saved answers')
    if snapshot: assert sha(STATE / snapshot) == identity


def score(domain, arm, *, answer_file=None):
    sys.path.insert(0, str(UPSTREAM))
    from evaluation.qa_eval_metrics import eval_from_spec, extract_boxed_answer, is_unknown, score_to_bool
    rows = read(answer_file or WORK / domain / f'answers-{arm}.json')['rows']
    counts = Counter()
    right = Counter()
    questions = [json.loads(l) for l in (DATA / 'questions.jsonl').read_text().splitlines()]
    eligible = graded = judge_pending = image = missing = truncated = 0
    for q in questions:
        if q['domain'] != domain: continue
        if q['image']: image += 1; continue
        name = q['eval_function'].split('|')[0]
        record = rows.get(q['id'])
        if name.startswith('llm_'):
            if record: judge_pending += 1
            continue
        if name not in {'mc_choice_match','mc_choice_set_match','norm_phrase_set_match','norm_phrase_set_match_ordered'}:
            raise ValueError('Unrecognized scorer: ' + name)
        eligible += 1
        if record is None: missing += 1; continue
        text = extract_boxed_answer(record['answer'])
        truncated += int(not record['completed'])
        ok = record['completed'] and not is_unknown(text) and score_to_bool(eval_from_spec(q['eval_function'], text, q['answer']))
        graded += 1
        counts[q['question_type']] += 1
        right[q['question_type']] += int(ok)
    print(json.dumps(dict(domain=domain, arm=arm, correct=right.total(), graded=graded,
                          text_deterministic_eligible=eligible, missing_deterministic=missing, truncated=truncated,
                          image_excluded=image, answered_pending_judge=judge_pending,
                          by_type={t: [right[t], counts[t]] for t in sorted(counts)}), indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='op', required=True)
    sub.add_parser('prepare')
    b = sub.add_parser('build')
    b.add_argument('domain', choices=DOMAIN)
    b.add_argument('--stop-after', type=int, default=100)
    for op in ('answer', 'score'):
        p = sub.add_parser(op)
        p.add_argument('domain', choices=DOMAIN)
        p.add_argument('arm', choices=('empty','memory'))
        if op == 'answer': p.add_argument('--limit', type=int)
        else: p.add_argument('--answer-file', type=Path, help='Score a separately recorded answer set.')
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if a.op == 'prepare': prepare()
    elif a.op == 'build':
        if not 1 <= a.stop_after <= 100: ap.error('--stop-after must be between 1 and 100')
        build(a.domain, a.stop_after)
    elif a.op == 'answer':
        if a.limit is not None and a.limit < 1: ap.error('--limit must be positive')
        answer(a.domain, a.arm, a.limit)
    else: score(a.domain, a.arm, answer_file=a.answer_file)
