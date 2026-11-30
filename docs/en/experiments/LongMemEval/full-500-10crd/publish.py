"""Publish one row per case, including each annotated chat and its rank."""
import csv
import json
from pathlib import Path
from collections import Counter
from io import StringIO

root=Path(__file__).resolve().parent
read=lambda p: json.loads(p.read_bytes())
cases={r['case']:r for r in (read(p) for p in (root/'cases').glob('*.json'))}
catalog=read(root.parent/'full-small-500/catalog.json')['cases']
assert len(cases)==len(catalog)==500 and {c['id'] for c in catalog}==cases.keys()
counts=Counter()
rows=[];table=[];captures=[]
for entry in catalog:
    c=cases[entry['id']]
    targets=c['annotated']
    ranking=c['ranking']
    assert c['candidates']==len(ranking)==len({s['chat'] for s in ranking})
    assert sorted(ranking,key=lambda s:(-s['score'],s['chat']))==ranking
    assert all(ranking[t['rank']-1]['source_session_id']==t['source_session_id'] for t in targets)
    counts['chats']+=len(ranking)
    if c['abstention']:
        counts['abs']+=1
        best=None
    else:
        counts['eligible']+=1
        best=min(t['rank'] for t in targets)
        counts['first']+=best==1
        counts['two']+=best<=2
        counts['exact2']+=best==2
        counts['alltwo']+=all(t['rank']<=2 for t in targets)
    def fmt(t):return f"{int(t['chat'].split('-')[1]):03d} @ {t['rank']}"
    ranks=', '.join(map(fmt,targets))
    row={'case_id':c['case'],'question':c['question'],'abstention':c['abstention'],'candidate_chats':len(ranking),
         'target_chat_at_rank':'' if best is None else ranks,'best_target_rank':best,'top_1_hit':None if best is None else best==1,
         'top_2_hit':None if best is None else best<=2,'annotated_source_ids_and_ranks':json.dumps(targets,ensure_ascii=False)}
    rows.append(row)
    question=' '.join(c['question'].split()).replace('|','\\|')
    display=ranks if best is not None else 'Abstention'
    table.append(f"| `{c['case']}` | {question} | {len(ranking)} | {display} | {best or '—'} |")
assert counts['chats']==23867 and counts['eligible']==470 and counts['abs']==30
def pct(n): return f"{n:,}/470 ({n/470:.1%})"
lines=['# MemT-10CRD routing on all 500 LongMemEval Small cases','',
       '| Routing outcome | Answerable cases |','|---|---:|',
       f"| First-ranked chat was an annotated source | {pct(counts['first'])} |",
       f"| At least one annotated source in the top two | {pct(counts['two'])} |",
       f"| First annotated source at exactly rank 2 | {pct(counts['exact2'])} |",
       f"| Every annotated source in the top two | {pct(counts['alltwo'])} |",'',
       'The router ranked the archived chats within each case, for 23,867 candidate scores in total. Each question was encoded alone in a fresh MemT session or loaded from the original 24-case experiment. We removed its projection onto the span of the same ten frozen control-question tensors using jointly fitted coefficients. We ranked by descending residual dot product, breaking ties by ascending local chat ID. All scores and annotated ranks on the original 24 cases were checked against the earlier run.','',
       'Each row gives every answer-bearing annotated chat and its rank. For example, `047 @ 1` means local session 47 ranked first. For multi-source questions, any one source qualifies for a hit. Top two includes rank 1. The 30 abstention cases are shown separately in the count and have no answer-bearing target. Their dataset-provided session IDs and ranks remain in the CSV for audit. This test measures retrieval only.','',
       '[Download the case table as CSV](case-ranks.csv) · [All candidate scores by case](cases/) · [Original ten-control method](../selected-24-qa/routed-mem-t/ten-control/REPORT.md)','',
       '| Case | Question | Candidate chats | Target chat @ rank | Best rank |','|---|---|---:|---|---:|',*table]
buf=StringIO();writer=csv.DictWriter(buf,rows[0].keys());writer.writeheader();writer.writerows(rows)
(root/'case-ranks.csv').write_text(buf.getvalue())
(root/'REPORT.md').write_text('\n'.join(lines)+'\n')
(root/'summary.json').write_text(json.dumps(counts,indent=2)+'\n')
print(dict(counts))
