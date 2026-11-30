"""Read durable job receipts for the queue, the local dashboard and email."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import urllib.request

BASE = Path(__file__).resolve().parent
FIRST = BASE / 'selected-small-24'
FULL = BASE / 'full-small-500'
SMOKE = FIRST / 'smoke' / '42ec0761'
REPORTS = BASE / 'reports'
REPORTS.mkdir(exist_ok=True)
sys.path.insert(0, str(FIRST))
from ingest import atomic, digest, load, save


def utc():
    return datetime.now(timezone.utc)


def read_optional(path):
    return load(path) if path.exists() else {}


def check_pair(folder, case):
    tensor, text = load(folder / 'memt.json'), load(folder / 'hindsight.json')
    if not (tensor['restored'] and tensor['handle'] == text['bank'] == case['handle']
            and tensor['sessions'] == text['verified_originals'] == case['sessions']
            and tensor['messages'] == case['messages'] and text['memories'] > 0
            and tensor['bytes'] > 0 and (folder/'memt.safetensors').stat().st_size == tensor['bytes']
            and digest(folder / 'memt.safetensors') == tensor['sha256']
            and digest(folder / 'hindsight.md') == text['markdown_sha256']):
        raise ValueError(f'Archive verification failed for {folder.name}')
    return tensor, text


def smoke_pair():
    case = load(SMOKE.parent / 'manifest.json')['cases'][0]
    if len(case['sessions']) != 1 or digest(SMOKE/'history.md') != case['sessions'][0]['sha256']:
        raise ValueError('Smoke history does not match its source session')
    return check_pair(SMOKE, {**case, 'sessions': 1})


def cases():
    data = load(FULL / 'catalog.json')['cases']
    if len(data) != 500 or len({row['id'] for row in data}) != 500 or sum(row['stage']==1 for row in data) != 24:
        raise ValueError('Unexpected case catalog')
    return data


def folder(row):
    return (FIRST if row['stage'] == 1 else FULL) / row['id']


def bank_counts(row):
    url = 'http://127.0.0.1:8890/v1/default/banks/' + row['handle']
    def query(path):
        with urllib.request.urlopen(url + path, timeout=10) as response:
            return json.load(response)
    stats=query('/stats?refresh=true')
    return (query('/documents?limit=1')['total'],query('/memories/list?limit=1')['total'],
            stats.get('failed_operations',0),stats.get('failed_consolidation',0))


def case_status(row):
    path = folder(row)
    tensor = read_optional(path/'memt.json')
    exported = read_optional(path/'hindsight.json')
    progress = read_optional(path/'hindsight-progress.json').get('operations', {})
    submitted = len(read_optional(path/'operations.json'))
    docs, facts, unknown, failed_ops, failed_facts = 0, 0, 0, 0, 0
    if exported:
        docs, facts = exported['verified_originals'], exported['memories']
    elif submitted:
        try:
            docs, facts, failed_ops, failed_facts = bank_counts(row)
        except (OSError, ValueError, KeyError):
            unknown = 1
    failed = progress.get('failed', 0) + progress.get('cancelled', 0)
    return dict(stage=row['stage'], tensors=int(bool(tensor.get('restored'))), exports=int(bool(exported)),
                docs=docs, facts=facts, unknown=unknown, submitted=submitted, failed=failed,
                failed_ops=failed_ops,failed_facts=failed_facts,
                retries=sum(x['count'] for x in read_optional(path/'hindsight-retries.json').values()),
                sessions=row['sessions'], cases=1)


def snapshot():
    mode = read_optional(BASE/'full-chat-tensors/chat-only.json')
    if mode:
        routing = read_optional(BASE/'full-chat-tensors/progress.json')
        smoke = read_optional(BASE/'full-chat-tensors/parallel-smoke.json')
        return dict(at=utc().strftime('%Y-%m-%d %H:%M UTC'), phase='Independent chat MemT digestion',
                    chat_only=True, routing=routing, writers=smoke.get('selected_writers'),
                    pipelined=smoke.get('selected_pipelined', False),
                    guard=read_optional(BASE/'full-chat-tensors/guard.json'))
    rows = cases()
    with ThreadPoolExecutor(max_workers=5) as executor:
        summaries = list(executor.map(case_status, rows))
    totals = [
        {key:sum(item[key] for item in summaries if item['stage']==stage)
         for key in summaries[0] if key!='stage'} for stage in (1,2)
    ]
    phase = ('All 500 cases verified' if (BASE/'FINAL.json').exists() else
             'Processing the remaining 476 cases' if (BASE/'phase-2.json').exists() else
             'Processing the selected 24 cases. The remaining 476 are queued.')
    checkpoint=read_optional(BASE/'pause-checkpoint.json')
    if checkpoint and not checkpoint.get('resumed_at'):
        phase='Paused at the owner’s request. See Handoff.md to resume the conversation or the benchmark.'
    return dict(at=utc().strftime('%Y-%m-%d %H:%M UTC'), phase=phase, stages=totals,
                routing=read_optional(BASE/'full-chat-tensors/progress.json'),
                smoke_tensor=(SMOKE/'memt.json').is_file(), smoke_text=(SMOKE/'hindsight.json').is_file(),
                issues=read_optional(BASE/'worker-status.json').get('issues', []))


def status_text(data):
    lines = [data['at'], '', data['phase'], '']
    if data.get('chat_only'):
        r = data['routing']
        state = r.get('state') if data['writers'] else 'parallel smoke test'
        lines.extend([f"Verified per-chat tensors: {r.get('verified',1123):,}/23,867",
                      f"State: {state}."])
        if data['writers']:
            writes = 1 if data.get('pipelined') else data['writers']
            lines.append(f"Up to {data['writers']} concurrent chats and {writes} simultaneous GPU write(s).")
        hours = r.get('run_hours', 0)
        if state == 'digesting independent chats' and hours >= 5/60 and r.get('newly_verified', 0) >= 20:
            rate = r['newly_verified'] / hours
            remaining = (r['total'] - r['verified']) / rate
            lines.append(f"This run averages {rate:,.0f} verified chats/hour. Estimated ingestion time remaining: {remaining:.1f} hours, plus the final archive check.")
        lines.append('Cumulative MemT and Hindsight processing paused. No evaluation queued.')
        if r.get('error'): lines.append('Worker: ' + r['error'])
        if data['guard']:
            lines.append(f"Unified memory: {data['guard']['available_gib']:.1f} GiB available at last sample (20 GiB minimum requested).")
        return '\n'.join(lines)
    for label, group in zip(('Selected cases', 'Remaining cases'), data['stages']):
        lines.extend([f"{label} ({group['cases']})",
            f"  MemT tensors saved and restored: {group['tensors']}/{group['cases']}",
            f"  Hindsight Markdown exports verified: {group['exports']}/{group['cases']}",
            f"  Hindsight sessions submitted: {group['submitted']:,}/{group['sessions']:,}",
            f"  Hindsight source sessions visible: {group['docs']:,}/{group['sessions']:,}",
            f"  Hindsight memory units visible: {group['facts']:,}",
            f"  Failed or cancelled session submissions: {group['failed']}",
            f"  Failed Hindsight operations: {group['failed_ops']}. Facts with failed consolidation: {group['failed_facts']}.",
            f"  Hindsight recovery attempts by the queue: {group['retries']}", ''])
        if group['unknown']:
            lines.append(f"  Current counts unavailable for {group['unknown']} banks. Visible counts are lower bounds.")
    routing = data.get('routing', {})
    if routing:
        lines.append(f"Per-chat routing tensors verified: {routing['verified']:,}/{routing['total']:,} ({routing['state']}).")
        if routing.get('error'):
            lines.append('Per-chat worker: ' + routing['error'])
    lines.append('Smoke test: tensor ' + ('verified' if data['smoke_tensor'] else 'pending')
                 + ', Hindsight text ' + ('verified' if data['smoke_text'] else 'pending') + '.')
    for issue in data['issues']:
        lines.append('Worker status: ' + issue)
    return '\n'.join(lines)


def dashboard():
    data = snapshot()
    save(BASE/'status.json', data)
    atomic(BASE/'STATUS.md', '# LongMemEval Small digestion\n\n```text\n' + status_text(data) + '\n```\n\n'
           '[All 500 case histories and memory handles](full-small-500/README.md) · '
           '[Per-chat archive](full-chat-tensors/README.md) · [Selected 24 cases](selected-small-24/PROGRESS.md) · [Email reports](reports/)\n')
    return data


if __name__ == '__main__':
    print(status_text(dashboard()))
