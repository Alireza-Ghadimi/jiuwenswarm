from pathlib import Path
import hashlib
import sys
import time
from datetime import datetime

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'jiuwen-memory-24'))
from worker import chunks, harness, open_memory, verify

def main():
    results = []
    store_root = root/'jiuwen-stores'
    store_root.mkdir(exist_ok=False)
    for case in harness.read(root/'manifest.json')['cases']:
        chat = case['id']
        session, = case['sessions']
        raw = (root/chat/'history.md').read_bytes()
        assert hashlib.sha256(raw).hexdigest() == session['sha256']
        store = store_root/chat
        store.mkdir()
        writes = list(chunks(raw.decode(),session['timestamp']))
        api,scope,security = open_memory(store,chat)
        units = []
        start = time.monotonic()
        try:
            for text in writes:
                added = api.add(text,scope,security=security,system_metadata={'infer':True},
                                occurred_at=datetime.fromisoformat(session['timestamp']))
                units.extend({'id':x.id,'content':x.content} for x in added)
            ingested = time.monotonic()-start
        finally:
            api.close()
        verified = False
        if units:
            verify(store,chat,[{'units':units}])
            verified = True
        result = dict(chat=chat,ingest_seconds=ingested,seconds=time.monotonic()-start,
                      verified=verified,units=len(units),writes=len(writes),source_sha256=session['sha256'])
        results.append(result)
        harness.write(root/'jiuwen.json',results)
        print(result,flush=True)

if __name__=='__main__':
    main()
