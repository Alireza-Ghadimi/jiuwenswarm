"""Prepare dated, role-preserving histories and publish their two memory stores."""
import argparse
from contextlib import contextmanager
from collections import Counter
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(os.environ.get('LME_ARCHIVE', Path(__file__).resolve().parent)).resolve()
REPO = Path.home() / 'Mem-Jiuwen'
RUNTIME = Path.home() / '.cache/mem-jiuwen'
STATE = RUNTIME / 'state'
REV = '98d7416c24c778c2fee6e6f3006e7a073259d48f'
PIN = 'd6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
DATA = RUNTIME / 'benchmarks/longmemeval-cleaned' / REV / 'longmemeval_s_cleaned.json'
API = 'http://127.0.0.1:8890/v1/default/banks'
MANIFEST = ROOT / 'manifest.json'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def atomic(path, data):
    if not isinstance(data, bytes):
        data = data.encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, path)


def save(path, data):
    atomic(path, json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def load(path):
    return json.loads(path.read_bytes())


def prepare(ids=None):
    if ids is None: ids = (REPO / 'test-id.md').read_text().split()
    if len(ids) != len(set(ids)) or digest(DATA) != PIN:
        raise ValueError('ID list contains duplicates or dataset checksum differs.')
    rows = {r['question_id']: r for r in load(DATA) if r['question_id'] in ids}
    if set(rows) != set(ids): raise ValueError('Unmatched question IDs')
    cases = []
    for qid in ids:
        row = rows[qid]
        folder = ROOT / qid
        folder.mkdir(exist_ok=True)
        records = []
        blocks = []
        offset = turns = 0
        for i,(source_id,date,session) in enumerate(zip(row['haystack_session_ids'],row['haystack_dates'],row['haystack_sessions'],strict=True),1):
            date_iso = datetime.strptime(date, '%Y/%m/%d (%a) %H:%M').replace(tzinfo=timezone.utc).isoformat()
            parts = [f'## Session {i:03d}\n\nRecorded date: {date}\n']
            for message in session:
                role = message['role']
                if role not in ('user','assistant') or not isinstance(message['content'],str):
                    raise ValueError(f'Unexpected message type at {qid}/{i}')
                parts.append(f"### {role.capitalize()}\n\n{message['content']}\n")
            block = '\n'.join(parts).encode()
            doc = f'session-{i:03d}'
            records.append(dict(document=doc,source_session_id=source_id,timestamp=date_iso,
                                turns=len(session),offset=offset,length=len(block),sha256=hashlib.sha256(block).hexdigest()))
            blocks.append(block); offset+=len(block)+1; turns+=len(session)
        body=b'\n'.join(blocks)
        history=folder/'history.md'
        history_hash=hashlib.sha256(body).hexdigest()
        if history.exists() and digest(history)!=history_hash: raise ValueError('Existing history differs: '+qid)
        atomic(history,body)
        cases.append(dict(id=qid,handle=f'lme-s-{qid}-{history_hash[:8]}',history_sha256=history_hash,
                          messages=turns,sessions=records))
    manifest=dict(dataset='xiaowu0162/longmemeval-cleaned',revision=REV,file=DATA.name,source_sha256=PIN,cases=cases)
    if MANIFEST.exists() and manifest!=load(MANIFEST):raise ValueError('Existing selection differs.')
    save(MANIFEST,manifest)
    print(len(cases),'cases,',sum(len(c['sessions']) for c in cases),'sessions,',sum(c['messages'] for c in cases),'messages',flush=True)


def documents(case, root=ROOT):
    history=root/case['id']/'history.md'
    if digest(history)!=case['history_sha256']:raise ValueError('History changed: '+str(history))
    with history.open('rb') as stream:
        for s in case['sessions']:
            stream.seek(s['offset']); data=stream.read(s['length'])
            if hashlib.sha256(data).hexdigest()!=s['sha256']:raise ValueError('Session hash differs')
            yield s,data.decode()


@contextmanager
def locked(path):
    with path.open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        yield


def clone(src,dst):
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as tmp,src.open('rb') as stream:
        shutil.copyfileobj(stream,tmp)
    os.replace(tmp.name,dst)


@contextmanager
def tracked_session(client, fmt, parser):
    """Record the session ID before opening its GPU slot for crash recovery."""
    from memt_sglang.client import MemTSession
    marker=Path(__file__).resolve().parent.parent/'native-session.json'
    session_id=uuid.uuid4().hex
    save(marker,dict(session=session_id))
    with MemTSession(client,fmt,parser,session=session_id) as native:
        yield native
    marker.unlink(missing_ok=True)


def recover_mine(client):
    import time
    marker=Path(__file__).resolve().parent.parent/'native-session.json'
    if not marker.exists():return
    sid=load(marker)['session']
    while True:
        try:
            client.close(sid)
        except Exception as error:
            message=str(error).lower()
            if 'unknown session' in message or 'does not exist' in message or 'session not found' in message:
                break
            if 'lease is held' in message or 'active operation' in message or 'already in use' in message:
                print('Waiting for the previous benchmark write lease to expire.',flush=True)
                time.sleep(45); continue
            raise
        break
    marker.unlink(missing_ok=True)


def memt():
    from memt_sglang.client import MemTSession,NativeClient,load_chat_format
    from transformers import AutoTokenizer
    sys.path.insert(0,str(REPO/'jiuwenswarm/channels/tui'))
    from memt_chat import snapshot_path
    os.environ['MEMT_RUNTIME_DIR']=str(RUNTIME)
    checkpoint=str(RUNTIME/'checkpoint')
    tok=AutoTokenizer.from_pretrained(checkpoint,local_files_only=True,trust_remote_code=False)
    fmt,parser=load_chat_format(checkpoint,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
    client=NativeClient('http://127.0.0.1:30000',timeout=900)
    recover_mine(client)
    for case in load(MANIFEST)['cases']:
        folder=ROOT/case['id']; receipt=folder/'memt.json'; frozen=folder/'memt.safetensors'
        work=STATE/('ingest-'+case['handle']+'.safetensors'); live=snapshot_path(case['handle'])
        with locked(folder/'memt.lock'):
            if receipt.exists():
                if digest(frozen)!=load(receipt)['sha256']:raise ValueError('Frozen tensor changed.')
                continue
            with tracked_session(client,fmt,parser) as writer:
                n=tokens=0
                for s,doc in documents(case):
                    tokens+=len(fmt.document(doc,has_memory=bool(n)))
                    writer.ingest(doc); n+=1
                result=writer.save_state(work.name,overwrite=work.exists())
                if result['path']!=work.name or result['publication']!='published':raise RuntimeError('MemT did not publish.')
            with tracked_session(client,fmt,parser) as validator:
                if not validator.load_state(work.name)['has_memory']:raise ValueError('Restored empty tensor.')
            clone(work,frozen); frozen.chmod(0o400)
            with locked(live.with_suffix('.lock')):
                if live.exists() and digest(live)!=digest(frozen):raise ValueError('Existing live tensor differs.')
                if not live.exists():clone(frozen,live)
            result=dict(sha256=digest(frozen),bytes=frozen.stat().st_size,sessions=n,messages=case['messages'],
                        document_tokens=tokens,restored=True,archive=str(frozen),tui_path=str(live),handle=case['handle'])
            save(receipt,result);work.unlink()
            print(datetime.now(timezone.utc),'MemT',case['id'],n,'sessions',tokens,'tokens verified',flush=True)


def api(case, suffix='', *, method='GET'):
    req=urllib.request.Request(API+'/'+case['handle']+suffix,method=method)
    with urllib.request.urlopen(req,timeout=90) as response:
        return json.load(response)


def pages(case, path):
    offset=0
    while True:
        response=api(case,f'{path}?limit=100&offset={offset}')
        items=response['items']; yield from items
        offset+=len(items)
        if offset>=response['total']:return
        if not items:raise RuntimeError('Unexpected empty page')


def retry_hindsight(case, key, endpoint):
    folder=ROOT/case['id']
    ledger=folder/'hindsight-retries.json'
    entries=load(ledger) if ledger.exists() else {}
    record=entries.get(key, {})
    count=record.get('count',0)
    now=time.time()
    # Hindsight already retries transient failures internally. Back off further
    # for terminal failures and keep every attempt visible in the case ledger.
    delay=min(86400, 300 * 2**min(count,9))
    if now-record.get('at',0)<delay:return
    try:
        api(case,endpoint,method='POST')
    except urllib.error.HTTPError as exc:
        if exc.code!=409:raise
    entries[key]={'count':count+1,'at':now}
    save(ledger,entries)
    print('Hindsight recovery requested',case['id'],key,count+1,flush=True)


def verify_hindsight(case):
    folder=ROOT/case['id']
    stats=api(case,'/stats?refresh=true')
    if stats.get('failed_consolidation'):
        retry_hindsight(case,'consolidation','/consolidation/recover')
        return False
    if stats['failed_operations']:
        return False
    if stats['pending_operations'] or stats.get('pending_consolidation') or stats.get('operations_by_status',{}).get('processing'):
        return False
    docs={d['id']:d for d in pages(case,'/documents')}
    expected={row['document'] for row in case['sessions']}
    if docs.keys()!=expected:raise ValueError(f"Document set mismatch {case['id']}: {len(docs)} vs {len(expected)}")
    normalized=[]
    # Mirrors Hindsight's sanitize_text for valid UTF-8 input. Tabs, newlines
    # and carriage returns are preserved. Always retain the original in history.md.
    removed_controls=bytes([*range(9),11,12,*range(14,32),127])
    for row,source in documents(case):
        doc=api(case,'/documents/'+row['document'])
        raw=source.encode()
        stored=doc['original_text'].encode()
        if stored==raw:continue
        stored_hash=hashlib.sha256(stored).hexdigest()
        if not (raw.translate(None,removed_controls)==stored and doc['content_hash']==stored_hash
                and doc['document_metadata'].get('history_sha256')==row['sha256']):
            raise ValueError(f"Stored document differs: {case['id']}/{row['document']}")
        normalized.append(dict(document=row['document'],source_sha256=row['sha256'],stored_sha256=stored_hash,
                               removed_controls={f'U+{n:04X}':raw.count(n) for n in removed_controls if n in raw}))
    # Offset pages can overlap when several facts share a creation timestamp.
    # Read the quiescent case in one request and reconcile with both server counts.
    total_nodes=stats['total_nodes']
    listing=api(case,f'/memories/list?limit={max(1,total_nodes)}')
    memories=listing['items']
    counts=Counter(m['fact_type'] for m in memories)
    if not (memories and len(memories)==len({m['id'] for m in memories})==listing['total']==total_nodes
            and counts==Counter(stats['nodes_by_fact_type'])):
        raise ValueError(f"Incomplete Hindsight export for {case['id']}: "
                         f"{len(memories)} rows, {listing['total']} listed, {total_nodes} expected")
    memories.sort(key=lambda m:(m['document_id'] or '',m['fact_type'] or '',m['id']))
    parts=[f"# Hindsight memory for {case['id']}\n\nBank `{case['handle']}` • {len(docs)} verified source sessions • {len(memories)} memory units\n"]
    if normalized:
        parts.append(f"Hindsight removed control characters when storing {len(normalized)} source session(s). "
                     "See the per-session hashes and character counts in `hindsight.json`. The complete submitted text is in `history.md`.\n")
    for m in memories:
        parts.append(f"## {m['fact_type']} · {m['document_id'] or 'cross-session'}\n\n{m['text']}\n\nMemory ID: `{m['id']}`\n")
    target=folder/'hindsight.md'
    atomic(target,'\n'.join(parts))
    save(folder/'hindsight.json',dict(bank=case['handle'],verified_originals=len(docs),memories=len(memories),
                                    byte_exact_originals=len(docs)-len(normalized),normalized_documents=normalized,
                                    counts=dict(counts),markdown_sha256=digest(target),
                                    stats=stats,exported_at=datetime.now(timezone.utc).isoformat()))
    return True


async def hindsight():
    # Use the same Hindsight client and retention item format as the installed provider.
    # Keep full pre-existing sessions, including 92 messages opening with an assistant turn.
    import asyncio
    from jiuwenswarm.agents.harness.common.memory.external_memory_builder import build_hindsight_provider
    cases=load(MANIFEST)['cases']
    pause_file=Path(__file__).resolve().parent.parent/'pause-checkpoint.json'
    paused_banks=load(pause_file)['banks'] if pause_file.exists() else {}
    if os.getenv('LME_CASE'):cases=[c for c in cases if c['id']==os.environ['LME_CASE']]
    if not cases:raise ValueError('No cases selected')
    for case in cases:
        folder=ROOT/case['id']; ledger=folder/'operations.json'; done=folder/'hindsight.json'
        if done.exists():
            if digest(folder/'hindsight.md')!=load(done)['markdown_sha256']:raise ValueError('Hindsight export changed.')
            continue
        pending=load(ledger) if ledger.exists() else {}
        provider=build_hindsight_provider({'base_url':'http://127.0.0.1:8890','bank_id':case['handle']})
        try:
            await provider.initialize(session_id=case['handle'])
            for row,text in documents(case):
                key=row['document']
                if key in pending:continue
                op=str(uuid.uuid5(uuid.NAMESPACE_URL,API+'/'+case['handle']+'/'+key+'/'+row['sha256']))
                item=provider._item(text,context='dated conversation between the user and the assistant',
                                    tags=['session:'+key],occurred_at=row['timestamp'])
                item['document_id']=key
                item['metadata']={'session_id':key,'history_sha256':row['sha256']}
                response=await provider._client.aretain_batch(bank_id=case['handle'],items=[item],
                            operation_id=op,retain_async=True)
                if not response.success or response.bank_id!=case['handle'] or response.operation_id!=op:
                    raise RuntimeError(f'Unexpected Hindsight submission receipt: {response}')
                pending[key]=op; save(ledger,pending)
            print(datetime.now(timezone.utc),'Hindsight enqueued',case['id'],len(pending),'sessions',flush=True)
        finally:await provider.shutdown()
    while True:
        complete=0
        for case in cases:
            folder=ROOT/case['id']
            if (folder/'hindsight.json').exists():complete+=1;continue
            ops=api(case,'/operations?limit=100')
            operation_list=ops['operations']
            if ops['total']>len(operation_list):
                offset=len(operation_list)
                while offset<ops['total']:
                    more=api(case,f'/operations?limit=100&offset={offset}')['operations']
                    if not more:break
                    operation_list.extend(more);offset+=len(more)
            index={o['id']:o for o in operation_list}
            progress=Counter(index[op]['status'] if op in index else 'unknown' for op in load(folder/'operations.json').values())
            save(folder/'hindsight-progress.json',dict(updated=datetime.now(timezone.utc).isoformat(),operations=dict(progress)))
            # Auto-consolidation reconciles the entire bank once resumed. Its
            # cancelled, superseded jobs need no replay. Retains still do.
            paused_ops=paused_banks.get(case['handle'],{}).get('operations',{})
            failed={o['id'] for o in operation_list if o['status'] in ('failed','cancelled')
                    and not (o['status']=='cancelled' and o['operation_type']=='consolidation'
                             and o['id'] in paused_ops)}
            # A failed batch parent retries its own failed children.
            failed_parents=failed.intersection(load(folder/'operations.json').values())
            for op in sorted(failed_parents or failed):
                retry_hindsight(case,op,f'/operations/{op}/retry')
            if failed:continue
            if progress=={'completed':len(case['sessions'])} and verify_hindsight(case):
                complete+=1; print('Hindsight verified',case['id'],flush=True)
        if complete==len(cases):break
        await asyncio.sleep(45)


if __name__=='__main__':
    import asyncio
    from collections import Counter
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('action',choices=['prepare','memt','hindsight'])
    action=args.parse_args().action
    with locked(ROOT/(action+'.lock')):
        if action=='prepare':prepare()
        elif action=='memt':memt()
        else:asyncio.run(hindsight())
