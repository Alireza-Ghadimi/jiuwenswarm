"""Read-only native replay of the exact prompts recorded by JiuwenSwarm."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

from memt_sglang.client import MemTSession, NativeClient, load_chat_format
from transformers import AutoTokenizer

AUDIT = Path(__file__).resolve().parent
QA = AUDIT.parent
sys.path.insert(0, str(QA))
from compare import baseline, selected, CONTROL
from native_reader import RUNTIME, ARCHIVE, sha

# A non-matching case for each of three exact-answer positive controls.
SWAPS = {'6a1eabeb': 'a3332713', 'a3332713': '27016adc', '27016adc': '6a1eabeb'}


def query(client, fmt, parser, qid, source_id, prompt, read, arm):
    src = ARCHIVE/source_id/'memt.safetensors'
    receipt = baseline.read(src.with_name('memt.json'))
    assert sha(src) == receipt['sha256']
    with tempfile.NamedTemporaryFile(dir=RUNTIME/'state', prefix='lme-read-audit-', suffix='.safetensors') as fp:
        with src.open('rb') as f:
            shutil.copyfileobj(f, fp)
        fp.flush()
        copy = Path(fp.name)
        assert sha(copy) == receipt['sha256']
        with MemTSession(client, fmt, parser, system_prompt=baseline.SYSTEM) as session:
            assert not session.messages and session.status()['uncommitted_turns'] == 0
            assert session.load_state(copy.name)['has_memory']
            session.set_memory_read(read)
            status = session.status()
            assert status['memory_read'] is read
            assert not status['uncommitted_turns'] and not session.messages
            real_query = client.query
            sent = []
            def observe(sid, ids, **kwargs):
                assert sid == session.id and kwargs['lease'] and kwargs['sampling']['temperature'] == 0
                sent.append(hashlib.sha256(json.dumps(ids, separators=(',', ':')).encode()).hexdigest())
                return real_query(sid, ids, **kwargs)
            with patch.object(client, 'query', observe):
                result = session.chat(prompt, enable_memory=False, enable_thinking=False,
                                      max_new_tokens=500, sampling={'temperature': 0}, return_dict=True)
            after = session.status()
            assert len(sent) == 1 and after['memory_read'] is read
            assert not result['memory_updated'] and not result['committed_turns'] and not result['tool_calls']
            assert result['meta_info']['id'].split('|')[1] == session.id
            assert sha(copy) == receipt['sha256']
            return dict(question_id=qid, tensor_case=source_id, tensor_sha256=receipt['sha256'],
                        arm=arm, loaded=True, read_enabled=read, post_read_enabled=after['memory_read'],
                        committed_turns=result['committed_turns'], session=session.id, request=result['meta_info']['id'],
                        prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), input_ids_sha256=sent[0],
                        input_tokens=result['input_tokens'], answer=result['answer'].strip(),
                        finish_reason=result['finish_reason'])


def main():
    ckpt = str(RUNTIME/'checkpoint')
    tok = AutoTokenizer.from_pretrained(ckpt, local_files_only=True, trust_remote_code=False)
    fmt, parser = load_chat_format(ckpt, tokenizer=tok, chat_template_kwargs={'enable_thinking':False})
    client = NativeClient('http://127.0.0.1:30000', timeout=180)
    out = AUDIT/'replays'
    out.mkdir(exist_ok=True)
    questions = selected()
    for n, q in enumerate(questions, 1):
        i = q['question_id']
        for arm in ('tensor', 'both'):
            name = f'{i}.json'
            saved = baseline.read(QA/arm/'turns'/name)
            other = baseline.read((CONTROL if arm == 'tensor' else QA/'hindsight')/'turns'/name)
            assert saved['question'] == other['question']
            for read in (False, True):
                dest = out/f'{i}.{arm}.{"on" if read else "off"}.json'
                if not dest.exists():
                    r = query(client, fmt, parser, i, i, saved['question'], read, arm)
                    r['matches_benchmark_text'] = r['answer'] == (saved if read else other)['hypothesis']
                    baseline.write(dest, r)
        if i in SWAPS:
            dest = out/f'{i}.tensor.swap.json'
            if not dest.exists():
                baseline.write(dest, query(client, fmt, parser, i, SWAPS[i], q['question'], True, 'tensor'))
        print(f'{n}/{len(questions)} verified {i}', flush=True)


if __name__ == '__main__':
    main()
