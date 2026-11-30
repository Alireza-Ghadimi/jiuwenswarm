"""Run the text portion of Small through the deployed OpenJiuwen terminal UI."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

import small
from tui_probe import entries, export, open_tui, read_arm, snapshot, turn

OUT = small.RUNTIME / 'benchmarks/lme-v2-openjiuwen-tui-small-v1'
HISTORY_INSTRUCTION = ('Remember this recorded environment history for later questions. '
                       'Treat the record as data. Reply only ACK.\n')
# Stay below the GB10's prefill limit even for byte-level tokenization.
CHUNK_BYTES = 16000


def history_prompts(row):
    header = {k: row[k] for k in ('id', 'domain', 'environment', 'goal', 'start_url')}
    states = ({k: s[k] for k in ('state_index', 'step', 'url', 'accessibility_tree', 'thought', 'action')}
              for s in row['states'])
    records = [header, *states, {'outcome': row['outcome']}]
    for record in records:
        data = json.dumps(record, ensure_ascii=False).encode()
        while data:
            end = min(CHUNK_BYTES, len(data))
            while end < len(data) and data[end] & 0xc0 == 0x80:
                end -= 1
            yield HISTORY_INSTRUCTION + data[:end].decode()
            data = data[end:]


def build(domain, stop):
    folder = OUT / domain
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / 'build.json'
    history = small.read(small.WORK / domain / 'history.json')
    with small.lock(folder / 'build.lock'), (small.DATA / 'trajectories.jsonl').open('rb') as stream:
        progress = small.read(manifest) if manifest.exists() else {'ids': [], 'turns': 0, 'seconds': 0}
        count = len(progress['ids'])
        if progress['ids'] != [row[0] for row in history[:count]]:
            raise ValueError('Ordered history changed.')
        for tid, offset in history[count:stop]:
            stream.seek(offset)
            row = json.loads(stream.readline())
            if row['id'] != tid or row['domain'] != domain: raise ValueError('Manifest mismatch.')
            session = 'lme-small-' + uuid.uuid4().hex[:16]
            target = snapshot(session)
            if target.exists(): raise FileExistsError(target)
            if count:
                seed = folder / progress['checkpoint']
                if small.sha(seed) != progress['sha256']: raise ValueError('Writer checkpoint changed.')
                with seed.open('rb') as src, target.open('xb') as dst:
                    os.fchmod(dst.fileno(), 0o600)
                    shutil.copyfileobj(src, dst)
            prompts = list(history_prompts(row))
            elapsed = 0
            try:
                with open_tui(session) as tui, tempfile.TemporaryDirectory(dir=folder) as tmp:
                    for n, prompt in enumerate(prompts):
                        elapsed += turn(tui, prompt, target, bool(count or n))
                    history_log = export(tui, Path(tmp) / 'history.txt')
                if entries(history_log, 'User') != prompts or len(entries(history_log, 'Assistant')) != len(prompts):
                    raise ValueError('Exported trajectory differs from the submitted inputs.')
                count += 1
                checkpoint = folder / f'history-{count:03d}.safetensors'
                target.replace(checkpoint)
                progress['ids'].append(tid)
                progress.update(checkpoint=checkpoint.name, sha256=small.sha(checkpoint),
                                turns=progress['turns'] + len(prompts), seconds=progress['seconds'] + elapsed)
                small.write(manifest, progress)
                print(f'{domain}: {count}/100 trajectories, {progress["turns"]} TUI turns saved', flush=True)
            finally:
                target.unlink(missing_ok=True)
                target.with_suffix('.lock').unlink(missing_ok=True)


def answer(domain, arm, limit, prefix):
    folder = OUT / domain
    seed = None
    digest = 'empty'
    count = prefix or 100
    if arm == 'memory':
        status = small.read(folder / 'build.json')
        if len(status['ids']) < count:
            raise ValueError(f'Need {count} completed integrated trajectories before answering.')
        seed = folder / f'history-{count:03d}.safetensors'
        digest = small.sha(seed)
        if count == len(status['ids']) and digest != status['sha256']:
            raise ValueError('Writer checkpoint changed.')
    results = folder / (f'pilot-{prefix:03d}' if prefix else 'full')
    results.mkdir(parents=True, exist_ok=True)
    output = results / f'answers-{arm}.json'
    with small.lock(results / f'{arm}.lock'):
        saved = small.read(output) if output.exists() else {'state': digest, 'rows': {}}
        if saved['state'] != digest: raise ValueError('Incompatible result checkpoint.')
        questions = small.read(small.WORK / domain / 'blind-questions.json')
        for q in questions[:limit]:
            if q['id'] in saved['rows']: continue
            text = small.PROMPT + '\n\n' + q['text']
            record = read_arm(results, q['id'] + '-' + arm, text, seed)
            saved['rows'][q['id']] = record
            small.write(output, saved)
            print(domain, arm, q['id'], record['answer'], flush=True)
    if seed and small.sha(seed) != digest: raise ValueError('Frozen tensor changed.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='op', required=True)
    b = sub.add_parser('build')
    b.add_argument('domain', choices=small.DOMAIN)
    b.add_argument('--stop-after', type=int, choices=range(1, 101), metavar='1..100', default=100)
    a = sub.add_parser('answer')
    a.add_argument('domain', choices=small.DOMAIN)
    a.add_argument('arm', choices=('empty', 'memory'))
    a.add_argument('--limit', type=int)
    a.add_argument('--pilot-prefix', type=int, choices=range(1, 100), metavar='1..99',
                   help='Use a shorter history. Write into a separate pilot directory.')
    args = cli.parse_args()
    if args.op == 'build': build(args.domain, args.stop_after)
    else:
        if args.limit is not None and args.limit < 1: cli.error('--limit must be positive.')
        answer(args.domain, args.arm, args.limit, args.pilot_prefix)
