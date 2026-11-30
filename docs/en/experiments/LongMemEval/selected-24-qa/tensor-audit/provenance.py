"""Independently link raw Small rows, writer inputs, frozen tensors, and reader calls."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

AUDIT = Path(__file__).resolve().parent
QA = AUDIT.parent
sys.path.insert(0, str(QA))
from compare import baseline, CONTROL
from native_reader import ARCHIVE, sha


def main():
    ids = (Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()
    manifest = baseline.read(ARCHIVE/'manifest.json')
    source = baseline.CACHE/'longmemeval-cleaned'/manifest['revision']/manifest['file']
    assert sha(source) == manifest['source_sha256'] == baseline.DATASHA
    raw = {r['question_id']: r for r in baseline.read(source) if r['question_id'] in ids}
    assert len(ids) == len(set(ids)) == len(raw) == 24
    assert [r['id'] for r in manifest['cases']] == ids
    records = []
    for case in manifest['cases']:
        i = case['id']
        row = raw[i]
        p = ARCHIVE/i
        history = (p/'history.md').read_bytes()
        assert hashlib.sha256(history).hexdigest() == case['history_sha256']
        receipt = baseline.read(p/'memt.json')
        tensor_hash = sha(p/'memt.safetensors')
        assert receipt['handle'] == case['handle'] == f"lme-s-{i}-{case['history_sha256'][:8]}"
        assert receipt['sha256'] == tensor_hash and receipt['sessions'] == len(case['sessions'])
        assert receipt['bytes'] == (p/'memt.safetensors').stat().st_size
        assert sum(m['turns'] for m in case['sessions']) == receipt['messages']
        blocks = []
        dates = []
        for n, (entry, sid, date, messages) in enumerate(zip(case['sessions'], row['haystack_session_ids'],
                         row['haystack_dates'], row['haystack_sessions'], strict=True), 1):
            assert entry['source_session_id'] == sid and entry['turns'] == len(messages)
            stamp = datetime.strptime(date, '%Y/%m/%d (%a) %H:%M')
            dates.append(stamp)
            assert entry['timestamp'] == stamp.replace(tzinfo=timezone.utc).isoformat()
            strings = [f'## Session {n:03d}\n\nRecorded date: {date}\n']
            strings.extend('### '+m['role'].capitalize()+'\n\n'+m['content']+'\n' for m in messages)
            encoded = '\n'.join(strings).encode()
            assert entry['sha256'] == hashlib.sha256(encoded).hexdigest()
            blocks.append(encoded)
        assert b'\n'.join(blocks) == history, f'Source mismatch in {i}'
        reversals = [(n, dates[n-1].isoformat(), dates[n].isoformat()) for n in range(1, len(dates)) if dates[n] < dates[n-1]]
        evidence = baseline.read(QA/'recall'/f'{i}.json')
        assert evidence['bank'] == receipt['handle'] and evidence['tensor_sha256'] == tensor_hash
        for arm in ('tensor','both'):
            turn = baseline.read(QA/arm/'turns'/f'{i}.json')
            native = baseline.read(QA/arm/'native'/f'{i}.json')
            raw_prompt = row['question'] if arm == 'tensor' else evidence['evidence']+'\n\nQuestion: '+row['question']
            assert turn['question_id'] == i and turn['question'] == raw_prompt
            assert hashlib.sha256(raw_prompt.encode()).hexdigest() == native['prompt_sha256']
            assert native['tensor_sha256'] == tensor_hash
            assert native['request_id'] == turn['completion_id'] and native['native_session'] == turn['completion_id'].split('|')[1]
            assert native['restored'] and native['read_enabled'] and not native['memory_updated']
        records.append(dict(question_id=i, question=row['question'], question_date=row['question_date'],
                            source_sessions=receipt['sessions'], source_messages=receipt['messages'], date_reversals=reversals,
                            supporting_session_ids=row['answer_session_ids'], document_tokens=receipt['document_tokens'],
                            history_sha256=case['history_sha256'], tensor_sha256=tensor_hash, tensor_bytes=receipt['bytes']))
    assert len({r['tensor_sha256'] for r in records}) == len(ids)
    baseline.write(AUDIT/'provenance.json', records)
    print(len(records), 'distinct matched tensors;', sum(r['source_sessions'] for r in records), 'matched source sessions')


if __name__ == '__main__':
    main()
