"""Read one frozen case tensor into a fresh native MemT session per request."""
import contextlib
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import traceback

RUNTIME=Path.home()/'.cache/mem-jiuwen'
ARCHIVE=Path(__file__).resolve().parent.parent/'selected-small-24'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def generate(job,client,fmt,parser):
    from memt_sglang.client import MemTSession
    routing = {}
    if job.get('mode') == 'manual-routing':
        path = Path(__file__).resolve().parent/'manual-routing'/'tensors'/(job['qid']+'.safetensors')
        checksum = job['tensor_sha256']
    elif job.get('mode') == 'memt-10crd-2-hindsight':
        prior = Path(__file__).resolve().parent/'routed-mem-t/ten-control/qa-top-two'
        receipt = json.loads((prior/'native'/f"{job['qid']}.json").read_bytes())
        routing = {key:receipt[key] for key in ('ranking','metric','source_weights','mean_sha256')}
        checksum = routing['mean_sha256']
        path = prior/'tensors'/f"{job['qid']}.safetensors"
    elif job.get('mode') in ('memt-10crd-2','memt-10crd-3'):
        from routed_memory import mean_top_sessions
        path, routing = mean_top_sessions(job)
        checksum = routing['mean_sha256']
    elif job.get('mode') in ('ten-control-routed','memt-10crd-hindsight'):
        from routed_memory import saved_residual_route
        path, routing = saved_residual_route(job)
        checksum = routing['ranking'][0]['tensor_sha256']
    elif job.get('mode') == 'routed-mem-t':
        from routed_memory import route
        path, routing = route(job, client, fmt, parser)
        checksum = routing['ranking'][0]['tensor_sha256']
    else:
        path = ARCHIVE/job['qid']/'memt.safetensors'
        checksum = json.loads(path.with_name('memt.json').read_bytes())['sha256']
        if checksum != job['tensor_sha256']:
            raise ValueError('Wrong source tensor')
    if sha(path) != checksum:
        raise ValueError('Corrupt source tensor')
    with tempfile.NamedTemporaryFile(prefix='lme-eval-',suffix='.safetensors',dir=RUNTIME/'state') as clone:
        with path.open('rb') as original:shutil.copyfileobj(original,clone)
        clone.flush()
        copy=Path(clone.name)
        if sha(copy)!=checksum:raise ValueError('Invalid copy')
        with MemTSession(client,fmt,parser,system_prompt=job['system']) as session:
            restored=session.load_state(copy.name)
            if not restored['has_memory'] or not session.memory_read:raise ValueError('Tensor unavailable')
            res=session.chat(job['prompt'],enable_memory=False,enable_thinking=False,return_dict=True,
                             max_new_tokens=job['max_tokens'],sampling={'temperature':job['temperature']})
            assert not res['memory_updated'] and res['committed_turns']==0 and not res['tool_calls']
            assert res['turn_completed'] or res['finish_reason']=='length'
            assert res['answer'].strip()
            if sha(copy)!=checksum:raise ValueError('Evaluation changed the tensor copy')
            return dict(**routing,native_session=session.id,request_id=res['meta_info'].get('id'),
                        restored=True,read_enabled=session.memory_read,tensor_sha256=checksum,
                        memory_updated=res['memory_updated'],input_tokens=res['input_tokens'],output_tokens=res['output_tokens'],
                        answer=res['answer'],finish_reason=res['finish_reason'])


def main():
    with contextlib.redirect_stdout(sys.stderr):
        from memt_sglang.client import NativeClient,load_chat_format
        from transformers import AutoTokenizer
        ckpt=str(RUNTIME/'checkpoint')
        tok=AutoTokenizer.from_pretrained(ckpt,trust_remote_code=False,local_files_only=True)
        fmt,parser=load_chat_format(ckpt,tokenizer=tok,chat_template_kwargs={'enable_thinking':False})
        client=NativeClient('http://127.0.0.1:30000',timeout=180)
    for line in sys.stdin:
        try:
            job=json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):result=generate(job,client,fmt,parser)
        except Exception:
            print(json.dumps({'error':traceback.format_exc()}),flush=True)
            return
        print(json.dumps(result),flush=True)


if __name__=='__main__':main()
