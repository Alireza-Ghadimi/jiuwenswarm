from pathlib import Path
import csv,hashlib,json
import numpy as np
from safetensors import safe_open
from safetensors.numpy import load_file,save_file
from inspect_sources import select

out=Path(__file__).resolve().parent
archive=out.parents[1]/'selected-24-chat-tensors'
source=out.parents[1]/'selected-small-24'
# Case-local session numbers and 1-based speaker-turn numbers selected during inspection.
plan={
'42ec0761':{45:[5],47:[7]},'f685340e':{2:[1],39:[1]},'7401057b':{11:[5],29:[1]},
'6a1eabeb':{20:[5],40:[1]},'5c40ec5b':{17:[5],51:[1]},'0977f2af':{21:[3],40:[3]},
'gpt4_5438fa52':{4:[1],25:[5]},'gpt4_fa19884d':{28:[9],34:[11]},'0db4c65d':{30:[1,3],40:[1]},
'gpt4_6dc9b45b':{22:[3],42:[1]},'gpt4_fe651585':{41:[1],47:[1,9]},'gpt4_1d80365e':{14:[1],33:[1]},
'a3332713':{31:[1],35:[7]},'27016adc':{12:[1],32:[3]},'e3038f8c':{8:[5,11],10:[1],16:[5]},
'720133ac':{23:[11],46:[1]},'157a136e':{38:[1],45:[3]},'e831120c':{14:[1],24:[1]},
'bc8a6e93_abs':{16:[3],29:[3]},'80ec1f4f_abs':{1:[11],9:[1],40:[1]},'2698e78f_abs':{1:[3],31:[5]},
'6aeb4375_abs':{33:[9],37:[3]},'a96c20ee_abs':{19:[1],52:[1]},'031748ae_abs':{40:[11],45:[3]}}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    index={(r['case_id'],r['chat_id']):r for r in csv.DictReader((archive/'index.csv').open())}
    sources={c['id']:c for c in json.loads((source/'manifest.json').read_bytes())['cases']}
    records={}
    for r in select():
        key=r['question_id']; paths=[]; evidence=[]; selections=[]
        raw=(source/key/'history.md').read_bytes()
        for n,turns in plan[key].items():
            chat=f'session-{n:03}'; idx=index[key,chat]; session=sources[key]['sessions'][n-1]
            path=archive/idx['tensor_path']
            text=raw[session['offset']:session['offset']+session['length']]
            assert hashlib.sha256(text).hexdigest()==idx['source_sha256']
            assert idx['state']=='verified' and r['haystack_session_ids'][n-1]==idx['source_session_id'] and sha(path)==idx['tensor_sha256']
            paths.append(path)
            selections.append(dict(chat=chat,source=idx['source_session_id'],sha256=idx['tensor_sha256']))
            for j in turns:
                t=r['haystack_sessions'][n-1][j-1]
                assert t['content'].strip() in text.decode()
                evidence.append(dict(chat=chat,date=r['haystack_dates'][n-1],turn=j,role=t['role'],passage=t['content']))
        assert 2<=len(paths)<=3
        parts=[load_file(p) for p in paths]
        assert all(z.keys()==parts[0].keys() for z in parts)
        mean={k:np.mean([z[k] for z in parts],axis=0,dtype=np.float64).astype(parts[0][k].dtype) for k in parts[0]}
        folder=out/'tensors';folder.mkdir(exist_ok=True)
        dest=folder/(key+'.safetensors')
        with safe_open(paths[-1],framework='np') as f: meta=f.metadata()
        save_file(mean,dest,metadata=meta)
        records[key]=dict(question=r['question'],question_date=r['question_date'],selected=selections,evidence=evidence,mean_sha256=sha(dest))
    assert set(records)==set(plan)
    (out/'routes.json').write_text(json.dumps(records,indent=2)+'\n')
if __name__=='__main__':main()
