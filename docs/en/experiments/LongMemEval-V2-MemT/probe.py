"""Probe native MemT history ingestion on the GB10 using a real trajectory prefix."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from memt_sglang.client import MemTSession, NativeClient, load_chat_format
from transformers import AutoTokenizer


def history_text(row, states):
    header = {key: row[key] for key in ('id', 'domain', 'environment', 'goal', 'start_url')}
    parts = [json.dumps(header, ensure_ascii=False)]
    for state in states:
        parts.append(json.dumps({key: state.get(key) for key in
                                 ('state_index', 'step', 'url', 'accessibility_tree', 'thought', 'action')},
                                ensure_ascii=False))
    return '\n'.join(parts)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    runtime = Path(os.environ.get('MEMT_RUNTIME_DIR', Path.home() / '.cache/mem-jiuwen'))
    parser.add_argument('--trajectories', type=Path, default=runtime / 'benchmarks/lme-v2-data/trajectories.jsonl')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file to preserve the previous run.')
    with args.trajectories.open('rb') as stream:
        row = json.loads(stream.readline())
    if row['id'] != '00332982':
        raise ValueError('Expected the first trajectory of the pinned release.')
    checkpoint = str(runtime / 'checkpoint')
    tok = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    fmt, parse = load_chat_format(checkpoint, tokenizer=tok, chat_template_kwargs={'enable_thinking': False})
    state_count = 0
    token_count = 0
    while token_count <= 32768 and state_count < len(row['states']):
        state_count += 1
        doc = history_text(row, row['states'][:state_count])
        token_count = len(fmt.document(doc, has_memory=False))
    assert token_count > 32768
    name = 'lme-v2-probe-' + uuid.uuid4().hex
    snapshot = runtime / 'state' / (name + '.safetensors')
    client = NativeClient('http://127.0.0.1:30000')
    result = {'protocol': 'text-only, first trajectory, unscored engineering probe',
              'trajectory_id': row['id'], 'prefix_states': state_count,
              'document_tokens': token_count, 'snapshot': str(snapshot),
              'chunk_tokens': client.capabilities()['chunk_tokens']}
    with MemTSession(client, fmt, parse) as writer:
        start = time.monotonic()
        writer.ingest(doc)
        result['ingest_s'] = time.monotonic() - start
        assert not writer.messages
        receipt = writer.save_state(snapshot.name)
        assert receipt['publication'] == 'published' and receipt['path'] == snapshot.name
    result['bytes'] = snapshot.stat().st_size
    result['sha256'] = digest(snapshot)
    q = ('What is the exact title of the company protocol named in the recorded task goal? '
         'Give only its title. If the history does not specify the title, answer UNKNOWN.')
    result['probe_question'] = q
    for label in ('empty', 'restored'):
        with MemTSession(client, fmt, parse) as reader:
            if label == 'restored':
                assert reader.load_state(snapshot.name)['has_memory']
            assert not reader.messages and not reader.tools
            start = time.monotonic()
            answer = reader.chat(q, enable_memory=False, enable_thinking=False, return_dict=True,
                                 max_new_tokens=128, sampling={'temperature': 0})
            assert answer['turn_completed'] and not answer['memory_updated']
            result[label] = {'answer': answer['answer'], 'input_tokens': answer['input_tokens'],
                             'query_s': time.monotonic() - start}
    # The ordinary TUI helper saves after answering. Give it a disposable copy.
    helper = Path.home() / 'Mem-Jiuwen/jiuwenswarm/channels/tui/memt_chat.py'
    copy = runtime / 'state' / ('tui-' + name + '.safetensors')
    with copy.open('xb') as dst, snapshot.open('rb') as src:
        os.fchmod(dst.fileno(), 0o600)
        shutil.copyfileobj(src, dst)
    try:
        env = {**os.environ, 'MEMT_RUNTIME_DIR': str(runtime), 'MEMT_CHECKPOINT': checkpoint}
        completed = subprocess.run([sys.executable, str(helper)], env=env, text=True, capture_output=True,
                                   input=json.dumps({'action': 'chat', 'session': name, 'memory': name, 'prompt': q}),
                                   check=True)
        bridge = json.loads(completed.stdout)
        assert bridge['restored'] and bridge['saved'] and Path(bridge['path']) == copy
        result['openjiuwen_tui_helper'] = {'answer': bridge['answer'], 'restored': True, 'saved_copy': True}
    finally:
        copy.unlink(missing_ok=True)
        copy.with_suffix('.lock').unlink(missing_ok=True)
    assert digest(snapshot) == result['sha256']
    result['frozen_snapshot_unchanged'] = True
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
