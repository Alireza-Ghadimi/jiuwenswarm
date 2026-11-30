"""Build one isolated, restorable MemT snapshot for each selected case/chat pair."""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import csv
import io
import os
from pathlib import Path
import shutil
import sys
import time
from uuid import uuid4

SELECTED = Path(__file__).resolve().parent
FULL_RUN = os.environ.get('LME_FULL_CHAT_TENSORS') == '1'
OUT = SELECTED.parent/'full-chat-tensors' if FULL_RUN else SELECTED
SOURCE = SELECTED.parent/'selected-small-24'
FULL_SOURCE = SELECTED.parent/'full-small-500'
os.environ['LME_ARCHIVE'] = str(SOURCE)
sys.path.insert(0, str(SOURCE))
from ingest import RUNTIME, STATE, atomic, digest, documents, load, locked, save

MARKER = OUT/'active-session.json'
STATUS = OUT/'progress.json'
INDEX = OUT/'index.csv'
FIELDS = ('case_id', 'chat_id', 'source_session_id', 'timestamp', 'messages',
          'source_sha256', 'tensor_path', 'receipt_path', 'state', 'tensor_sha256')


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def catalog():
    manifest = load(SOURCE/'manifest.json')
    cases = manifest['cases']
    expected = (Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()
    if [c['id'] for c in cases] != expected or len(set(expected)) != 24:
        raise ValueError('Selection differs from the selected 24 cases')
    if FULL_RUN:
        (OUT/'cases').mkdir(exist_ok=True)
        for case in cases:
            prior = SELECTED/'cases'/case['id']
            link = OUT/'cases'/case['id']
            if not link.exists():
                link.symlink_to(prior, target_is_directory=True)
            if link.resolve() != prior or not prior.is_dir():
                raise ValueError(f'Invalid selected archive link: {link}')
        cases = cases + load(FULL_SOURCE/'manifest.json')['cases']
        catalog_ids = [r['id'] for r in load(FULL_SOURCE/'catalog.json')['cases']]
        if [c['id'] for c in cases] != catalog_ids or len(set(catalog_ids)) != 500:
            raise ValueError('Full manifest differs from 500-case catalog')
    rows = {}
    for case in cases:
        for chat in case['sessions']:
            key = (case['id'], chat['document'])
            if key in rows:
                raise ValueError(f'Duplicate case/chat key {key}')
            folder = Path('cases')/key[0]/key[1]
            rows[key] = dict(case_id=key[0], chat_id=key[1], source_session_id=chat['source_session_id'],
                             timestamp=chat['timestamp'], messages=chat['turns'], source_sha256=chat['sha256'],
                             tensor_path=str(folder/'memt.safetensors'), receipt_path=str(folder/'receipt.json'))
    if len(rows) != (23867 if FULL_RUN else 1123):
        raise ValueError(f'Unexpected chat count {len(rows)}')
    return cases, rows


def verified(row):
    receipt_path = OUT/row['receipt_path']
    path = OUT/row['tensor_path']
    if not receipt_path.parent.exists():
        return ''
    receipt = load(receipt_path)
    if (any(receipt.get(k) != v for k, v in row.items()) or not receipt['restored']
            or receipt['writer_session'] == receipt['validator_session'] or receipt['documents_ingested'] != 1
            or receipt['bytes'] <= 0 or path.stat().st_size != receipt['bytes'] or digest(path) != receipt['tensor_sha256']):
        raise ValueError(f'Archive verification failed for {path}')
    return receipt['tensor_sha256']


def write_index(rows, completed):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, FIELDS)
    writer.writeheader()
    for key, row in rows.items():
        writer.writerow(dict(**row, state='verified' if key in completed else 'pending',
                             tensor_sha256=completed.get(key, '')))
    atomic(INDEX, buffer.getvalue())


def progress(state, rows, completed, key=None, error=None):
    save(STATUS, dict(state=state, updated_utc=now(), total=len(rows), verified=len(completed),
                      current_case=key[0] if key else None, current_chat=key[1] if key else None,
                      error=error))


def recover_session(client, marker_path=MARKER):
    if not marker_path.exists():
        return
    marker = load(marker_path)
    if client.capabilities(refresh=True)['epoch'] == marker['epoch']:
        try:
            client.close(marker['session'])
        except Exception as exc:
            if not any(s in str(exc).lower() for s in ('unknown session', 'does not exist', 'session not found')):
                raise
    marker_path.unlink()


@contextmanager
def fresh_session(client, fmt, parser, marker_path=MARKER):
    from memt_sglang.client import MemTSession
    session_id = uuid4().hex
    save(marker_path, dict(epoch=client.capabilities()['epoch'], session=session_id))
    with MemTSession(client, fmt, parser, session=session_id) as session:
        yield session
    marker_path.unlink()


def build_one(row, text, client, fmt, parser, dest=OUT, marker_path=MARKER, ingest_guard=None):
    final = (dest/row['tensor_path']).parent
    pending = final.with_name('.'+final.name+'.pending')
    pending.mkdir(parents=True, exist_ok=True)
    temp = STATE/f"lme-chat-{row['case_id']}-{row['chat_id']}.safetensors"
    with fresh_session(client, fmt, parser, marker_path) as writer:
        with ingest_guard if ingest_guard is not None else nullcontext():
            writer.ingest(text)
        result = writer.save_state(temp.name, overwrite=temp.exists())
        if result['publication'] != 'published' or result['path'] != temp.name:
            raise RuntimeError('Native export failed')
    with fresh_session(client, fmt, parser, marker_path) as validator:
        result = validator.load_state(temp.name)
        if not result['has_memory'] or not validator.status()['memory_read']:
            raise RuntimeError('Independent restore failed')
    archived = pending/'memt.safetensors'
    fingerprint = digest(temp)
    # Both paths are on the GB10 data volume. Moving keeps a single copy of each snapshot.
    if temp.stat().st_dev == pending.stat().st_dev:
        os.replace(temp, archived)
    else:
        shutil.copyfile(temp, archived)
    if digest(archived) != fingerprint:
        raise ValueError(f'Copy verification failed for {archived}')
    archived.chmod(0o400)
    with archived.open('rb') as f:
        os.fsync(f.fileno())
    save(pending/'receipt.json', dict(**row, tensor_sha256=fingerprint, bytes=archived.stat().st_size,
                                      documents_ingested=1, restored=True, writer_session=writer.id,
                                      validator_session=validator.id, verified_utc=now()))
    pending.rename(final)
    temp.unlink(missing_ok=True)
    return fingerprint


def main():
    cases, rows = catalog()
    completed = {}
    key = None
    try:
        for key, row in rows.items():
            fingerprint = verified(row)
            if fingerprint:
                completed[key] = fingerprint
        write_index(rows, completed)
        if FULL_RUN:
            case_ids = [case['id'] for case in load(FULL_SOURCE/'manifest.json')['cases']]
            while any(not (FULL_SOURCE/i/'memt.json').is_file() for i in case_ids):
                progress('queued behind case-level MemT writer', rows, completed)
                time.sleep(60)
        progress('starting', rows, completed)
        from memt_sglang.client import NativeClient, load_chat_format
        from transformers import AutoTokenizer
        checkpoint = str(RUNTIME/'checkpoint')
        tok = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
        fmt, parser = load_chat_format(checkpoint, tokenizer=tok, chat_template_kwargs={'enable_thinking': False})
        client = NativeClient('http://127.0.0.1:30000', timeout=900)
        recover_session(client)
        selected_ids = set((Path.home()/'Mem-Jiuwen/test-id.md').read_text().split())
        for case in cases:
            source_root = SOURCE if case['id'] in selected_ids else FULL_SOURCE
            for chat, source in documents(case, source_root):
                key = case['id'], chat['document']
                if key in completed:
                    continue
                progress('digesting', rows, completed, key)
                completed[key] = build_one(rows[key], source, client, fmt, parser)
                if not FULL_RUN or len(completed) % 32 == 0:
                    write_index(rows, completed)
                print(f'{now()} {len(completed)}/{len(rows)} verified {key[0]}/{key[1]} {chat["source_session_id"]}', flush=True)
        write_index(rows, completed)
        progress('verifying all archives', rows, completed)
        for key, row in rows.items():
            if verified(row) != completed[key]:
                raise ValueError(f'Final verification failed for {key}')
        progress('complete', rows, completed)
        if FULL_RUN:
            save(OUT/'complete.json', dict(verified=len(completed), at=now()))
    except Exception as exc:
        progress('error', rows, completed, key, str(exc))
        raise


if __name__ == '__main__':
    with locked(OUT/'worker.lock'):
        main()
