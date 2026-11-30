from pathlib import Path
import hashlib,json
from collections import Counter

out=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
routes=read(out/'routes.json')
refs=read(out.parents[1]/'no-memory-qa/references.json')
auto=out.parent/'routed-mem-t/ten-control'
methods={'Manual, 2–3':out,'MemT-10CRD-2':auto/'qa-top-two','MemT-10CRD-3':auto/'qa-top-three','MemT-10CRD':auto/'qa','No memory':out.parents[1]/'no-memory-qa'}
labels={m:{i:read(p/'grades'/(i+'.json'))['autoeval_label']['label'] for i in routes} for m,p in methods.items()}
lines=['# Manually routed MemT on 24 LongMemEval Small cases','',
'For each question, we inspected dated source conversations, starting from the benchmark’s evidence-session annotations, and selected two or three whole-chat tensors before running the reader. We took their coordinate-wise arithmetic mean with equal weights, using the same float64 accumulation and output dtype as MemT-10CRD-2/3. JiuwenSwarm passed only the original question and the standard concise-answer instruction to a fresh native MemT session that restored the mean tensor read-only. The reference answer and evidence passages were used for route review and grading only. All 24 questions used the original local MemT yes/no judge.','',
'| Method | Overall | Answerable | Abstentions |','|---|---:|---:|---:|']
for method,lab in labels.items():
 score=lambda ids:f'{sum(lab[i] for i in ids)}/{len(ids)}'
 lines.append(f"| {method} | {score(list(routes))} | {score([i for i in routes if not i.endswith('_abs')])} | {score([i for i in routes if i.endswith('_abs')])} |")
lines+=['','**Judge discrepancy.** The local judge credited the movie-marathon answer. The reply gives two weeks plus one week (3 weeks). The source gives two weeks plus one and a half (3.5 weeks). Correcting that verdict gives the manual arm 6/24 overall and 4/18 answerable. Automatic-method entries retain their recorded local-judge labels.','','## Case results','',
'Session numbers are local to each case. The evidence links lead to dated passages from the original source chats. Six abstention questions have related conversations but lack the requested fact. For Seattle, the June attendance date comes from session 42 and the October date belongs to the benchmark question metadata. The original comparison protocol omits the question date from the reader prompt. Session 22 supplies film-related context only. The age question implies the user is 32, and the appliance chats identify both gadgets without explicitly dating the Instant Pot purchase.','',
'| Case | Question | Selected sessions | Manual | Auto top 2 | Reference | Manual tensor answer |','|---|---|---|---|---|---|---|']
notes=[];sessions=set()
def esc(x):return ' '.join(str(x).split()).replace('|','\\|')
for i,r in routes.items():
 native=read(out/'native'/(i+'.json'));turn=read(out/'turns'/(i+'.json'));g=read(out/'grades'/(i+'.json'))
 assert native['restored'] and native['read_enabled'] and not native['memory_updated']
 assert native['tensor_sha256']==r['mean_sha256'] and turn['question']==r['question']
 assert native['prompt_sha256']==hashlib.sha256(r['question'].encode()).hexdigest()
 assert turn['hypothesis']==g['hypothesis'] and native['answer'].strip()==turn['hypothesis']
 assert native['native_session'] not in sessions
 sessions.add(native['native_session'])
 selected=', '.join(s['chat'][-3:] for s in r['selected'])
 passed=lambda m:'Pass' if labels[m][i] else 'Fail'
 lines.append(f"| [{i}](EVIDENCE.md#{i}) | {esc(r['question'])} | {selected} | {passed('Manual, 2–3')} | {passed('MemT-10CRD-2')} | {esc(refs[i]['answer'])} | {esc(turn['hypothesis'])} |")
 notes.extend([f'## {i}','',r['question'],''])
 for e in r['evidence']:
  notes.extend([f"**{e['chat']}, turn {e['turn']}, {e['role']}, {e['date']}**",'','> '+e['passage'].replace('\n','\n> '),''])
lines+=['','The rare-item case fits within three chats because session 008 mentions both 12 figurines and 57 records. Sessions 010 and 016 supply the five books and 25 coins. Session 011 repeats the record count. The full evidence passages, selection IDs, and tensor checksums are available in the [evidence log](EVIDENCE.md) and [route manifest](routes.json).']
(out/'REPORT.md').write_text('\n'.join(lines)+'\n')
(out/'EVIDENCE.md').write_text('# Dated passages used for manual selection\n\n'+'\n'.join(notes))
print('\n'.join(lines[4:11]));print('changes vs automatic',[(i,labels['Manual, 2–3'][i]) for i in routes if labels['Manual, 2–3'][i]!=labels['MemT-10CRD-2'][i]])
print('route widths',Counter(len(r['selected']) for r in routes.values()))
