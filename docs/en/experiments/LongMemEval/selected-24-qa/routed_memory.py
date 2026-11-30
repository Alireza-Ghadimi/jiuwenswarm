"""Route a raw question to one verified chat snapshot within its benchmark case."""
import csv
import hashlib
import math
from pathlib import Path
from uuid import uuid4

import numpy as np
from safetensors.numpy import load

from native_reader import ARCHIVE, RUNTIME
import json


def layers(blob):
    return {key: value.ravel().astype(np.float64) for key, value in load(blob).items()}


def route(job, client, fmt, parser):
    from memt_sglang.client import MemTSession
    case_id = job['qid']
    archive = ARCHIVE.parent/'selected-24-chat-tensors'
    with (archive/'index.csv').open() as stream:
        chats = [r for r in csv.DictReader(stream) if r['case_id'] == case_id]
    cases = json.loads((ARCHIVE/'manifest.json').read_bytes())['cases']
    case = next(c for c in cases if c['id'] == case_id)
    if [(r['chat_id'], r['source_session_id']) for r in chats] != [
            (s['document'], s['source_session_id']) for s in case['sessions']]:
        raise ValueError('Incomplete or mismatched chat index')
    snapshot = RUNTIME/'state'/f'lme-route-{uuid4().hex}.safetensors'
    try:
        with MemTSession(client, fmt, parser) as writer:
            writer.ingest(job['prompt'])
            receipt = writer.save_state(snapshot.name)
            if receipt['publication'] != 'published' or receipt['path'] != snapshot.name:
                raise RuntimeError('Question snapshot was not published')
        blob = snapshot.read_bytes()
        query = layers(blob)
        query_hash = hashlib.sha256(blob).hexdigest()
    finally:
        snapshot.unlink(missing_ok=True)
    ranks = []
    for chat in chats:
        path = archive/chat['tensor_path']
        blob = path.read_bytes()
        if chat['state'] != 'verified' or hashlib.sha256(blob).hexdigest() != chat['tensor_sha256']:
            raise ValueError(f'Invalid candidate {path}')
        state = layers(blob)
        if query.keys() != state.keys() or any(query[k].shape != state[k].shape for k in query):
            raise ValueError(f'Incompatible snapshot {path}')
        score = float(sum(np.dot(query[k],state[k]) for k in sorted(query)))
        if not math.isfinite(score):
            raise ValueError('Invalid dot product')
        ranks.append(dict(chat_id=chat['chat_id'], source_session_id=chat['source_session_id'],
                          tensor_path=chat['tensor_path'], tensor_sha256=chat['tensor_sha256'], dot_product=score))
    ranks.sort(key=lambda r: (-r['dot_product'],r['chat_id']))
    return archive/ranks[0]['tensor_path'], dict(metric="dot_product", question_tensor_sha256=query_hash, ranking=ranks)


def saved_residual_route(job):
    root = Path(__file__).resolve().parent/'routed-mem-t'
    case = next(c for c in json.loads((root/'ten-control/results.json').read_bytes())['cases']
                if c['case'] == job['qid'])
    assert case['question'] == job.get('routing_question',job['prompt'])
    sources = json.loads((root/'dot-product/native'/f"{job['qid']}.json").read_bytes())['ranking']
    by_id = {c['chat_id']: c for c in sources}
    assert set(by_id) == {s['chat'] for s in case['scores']}
    ranked = sorted(case['scores'], key=lambda s: (-s['residual_dot'], s['chat']))
    assert ranked[0]['chat'] == case['routing']['residual_dot']['selected']
    ranking = [dict(chat_id=s['chat'], residual_dot=s['residual_dot'],
                    tensor_path=by_id[s['chat']]['tensor_path'], tensor_sha256=by_id[s['chat']]['tensor_sha256'])
               for s in ranked]
    return ARCHIVE.parent/'selected-24-chat-tensors'/ranking[0]['tensor_path'], dict(metric='ten_control_residual_dot', ranking=ranking)


def mean_top_sessions(job):
    from safetensors import safe_open
    from safetensors.numpy import save_file

    _, receipt = saved_residual_route(job)
    count, directory = {'memt-10crd-2':(2,'qa-top-two'), 'memt-10crd-3':(3,'qa-top-three')}[job['mode']]
    selected = receipt['ranking'][:count]
    assert len({s['chat_id'] for s in selected}) == count
    parts = []
    for source in selected:
        path = ARCHIVE.parent/'selected-24-chat-tensors'/source['tensor_path']
        blob = path.read_bytes()
        if hashlib.sha256(blob).hexdigest() != source['tensor_sha256']:
            raise ValueError(f'Corrupt tensor {path}')
        parts.append(load(blob))
    first = parts[0]
    for part in parts[1:]:
        if first.keys() != part.keys() or any(first[k].shape != part[k].shape or first[k].dtype != part[k].dtype for k in first):
            raise ValueError('Incompatible session tensors')
    mean = {k: np.mean([part[k] for part in parts],axis=0,dtype=np.float64).astype(first[k].dtype) for k in first}
    folder = Path(__file__).resolve().parent/'routed-mem-t/ten-control'/directory/'tensors'
    folder.mkdir(parents=True,exist_ok=True)
    target = folder/(job['qid']+'.safetensors')
    temp = folder/(uuid4().hex+'.safetensors')
    with safe_open(path,framework='np') as f:
        metadata = f.metadata()
    try:
        save_file(mean,temp,metadata=metadata)
        checksum = hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target, dict(**receipt,mean_sha256=checksum,source_weights=[1/count]*count)
