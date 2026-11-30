import json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
data=next((Path.home()/'.cache/mem-jiuwen/benchmarks/longmemeval-cleaned').glob('*/longmemeval_s_cleaned.json'))
def select():
    rows={r['question_id']:r for r in json.loads(data.read_bytes())}
    return [rows[q] for q in (Path.home()/'Mem-Jiuwen/test-id.md').read_text().split()]
if __name__=='__main__':
 for r in select():
    print('\n',r['question_id'],r['question_date'],r['question'])
    for n,(sid,chat,date) in enumerate(zip(r['haystack_session_ids'],r['haystack_sessions'],r['haystack_dates']),1):
        if sid not in r['answer_session_ids']:continue
        print(n,date,[(i,t['content'][:580]) for i,t in enumerate(chat,1) if t.get('has_answer')])
