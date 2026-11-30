"""Change the question framing and date while holding archive, retrieval and decoding fixed."""
from replay import AUDIT, QA, RUNTIME, query, baseline, NativeClient, AutoTokenizer, load_chat_format

CUE = 'Answer the question based on the relevant chat history stored in your memory.'


def main():
    out = AUDIT/'dated'
    out.mkdir(exist_ok=True)
    ckpt = str(RUNTIME/'checkpoint')
    tok = AutoTokenizer.from_pretrained(ckpt, local_files_only=True, trust_remote_code=False)
    fmt, parser = load_chat_format(ckpt, tokenizer=tok, chat_template_kwargs={'enable_thinking':False})
    client = NativeClient('http://127.0.0.1:30000', timeout=180)
    for n, case in enumerate(baseline.read(AUDIT/'provenance.json'), 1):
        i = case['question_id']
        parts = [f"Current Date: {case['question_date']}", f"Question: {case['question']}", 'Answer:']
        evidence = baseline.read(QA/'recall'/f'{i}.json')['evidence']
        for arm, read, use_text in [('none',False,False), ('tensor',True,False), ('hindsight',False,True), ('both',True,True)]:
            dest = out/f'{i}.{arm}.json'
            if not dest.exists():
                header = CUE + ('\n\n'+evidence if use_text else '')
                prompt = header+'\n\n'+'\n'.join(parts)
                result = query(client, fmt, parser, i, i, prompt, read, arm)
                baseline.write(dest, result)
        print(f'Dated prompt {n}/24', flush=True)

if __name__ == '__main__':
    main()
