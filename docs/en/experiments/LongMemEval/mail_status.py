"""Send each authorized benchmark report at most once per reporting slot."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import argparse
import fcntl
import signal
from gmail_job import Gmail, RECIPIENT
from job_state import BASE, FIRST, FULL, SMOKE, REPORTS, atomic, dashboard, load, save, smoke_pair, status_text, utc


def run(kind):
    if kind == 'status' and (BASE/'full-chat-tensors/chat-only.json').exists() and (BASE/'full-chat-tensors/complete.json').exists():
        kind='chat-final'
    if kind == 'chat-final' and not (BASE/'full-chat-tensors/complete.json').exists():
        raise RuntimeError('Chat archive verification pending')
    if kind == 'status' and ((REPORTS/'final.json').exists() or (BASE/'full-chat-tensors/chat-only.json').exists() and (REPORTS/'chat-final.json').exists()):
        return
    now = utc()
    if kind == 'status':
        start = datetime.fromisoformat(load(BASE/'mail-schedule.json')['anchor'])
        interval = timedelta(hours=2)
        elapsed = (now-start) // interval
        if elapsed < 0:
            return
        due = start + elapsed * interval
        key = 'status-' + due.strftime('%Y%m%d-%H%M')
        label = 'Status ' + due.strftime('%Y-%m-%d %H:%M UTC')
    else:
        key = kind
        label = {'smoke':'Smoke test passed', 'final':'All 500 cases verified','chat-final':'All 23,867 per-chat MemT tensors verified'}[kind]
    receipt = REPORTS / (key+'.json')
    if receipt.exists():
        return
    if kind == 'final' and not (BASE/'FINAL.json').exists():
        raise RuntimeError('Full archive verification pending')
    tag = 'LME20261120' + key.replace('-', '')
    subject = f'LongMemEval Small GB10 | {label} [{tag}]'
    intro = ''
    if kind == 'smoke':
        tensor, text = smoke_pair()
        intro = (f"The first session of test 42ec0761 passed ingestion in both stores. "
                 f"It contains {tensor['messages']} messages and {tensor['document_tokens']:,} MemT input tokens. "
                 f"MemT restored the {tensor['bytes']:,}-byte frozen tensor in a fresh native session. "
                 f"Hindsight returned the exact source session and exported {text['memories']} memory units.\n\n"
                 f"OpenJiuwen tensor and Hindsight bank: {tensor['handle']}\n"
                 f"Frozen tensor: {SMOKE/'memt.safetensors'}\nText memory: {SMOKE/'hindsight.md'}\n"
                 f"Source history: {SMOKE/'history.md'}\nTensor SHA-256: {tensor['sha256']}\n"
                 f"Text SHA-256: {text['markdown_sha256']}\n\n")
    body = (intro + status_text(dashboard()) + '\n\n'
            f"GB10 archive index: {FULL/'README.md'}\nLive job status: {BASE/'STATUS.md'}\n"
            f"Selected cases: {FIRST/'README.md'}\n"
            + ('The scheduled updates end with this final report.' if kind in ('final','chat-final') else
               'The GB10 sends a status email every two hours while the job runs.'))
    atomic(REPORTS/(key+'.md'), f'# {subject}\n\n'+body+'\n')
    if kind == 'smoke':
        atomic(BASE/'SMOKE-REPORT.md', f'# LongMemEval smoke test\n\n'+body+'\n')
    with Gmail() as gmail:
        def sent_ids():
            result = gmail.call('gmail.search_email_ids', {'query':f'in:sent to:{RECIPIENT} subject:{tag}','max_results':5})
            return result['structuredContent']['message_ids']
        prior = sent_ids()
        if prior:
            message_id = prior[0]
        else:
            result = gmail.call('gmail.send_email', dict(to=RECIPIENT,subject=subject,
                payload={'mime_type':'text/plain','body':{'content':body}},response_fields=['id','thread_id']))
            data = result.get('structuredContent') or {}
            message_id = data.get('id') or data.get('message',{}).get('id')
            if not message_id:
                ids = sent_ids()
                if not ids:
                    raise RuntimeError('Gmail has not returned a sent message ID yet')
                message_id = ids[0]
    save(receipt, dict(message_id=message_id, at=utc().isoformat(), to=RECIPIENT, subject=subject))
    print(f'Sent {key}. Gmail message {message_id}', flush=True)


if __name__ == '__main__':
    args=argparse.ArgumentParser()
    args.add_argument('kind', choices=['smoke','status','final','chat-final'])
    kind=args.parse_args().kind
    with (REPORTS/'mail.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        signal.alarm(180)
        run(kind)
