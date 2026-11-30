from tempfile import TemporaryDirectory
from pathlib import Path
from memory import open_memory, Context
with TemporaryDirectory() as tmp:
    api,scope,sec = open_memory(Path(tmp),'smoke')
    units=api.add('Recorded date: 2023-07-12. User: I keep my spare telescope in the violet locker at Harbor Observatory. Assistant: I will remember where you keep your spare telescope.',scope,security=sec,system_metadata={'infer':True})
    print('ADD',[(u.id,u.content) for u in units],flush=True)
    api.close()
    api,scope,sec=open_memory(Path(tmp),'smoke')
    hits=api.search('Where do I keep my spare telescope?',Context(scope),security=sec,top_k=10).items
    print('HITS',[(h.unit_id,h.content) for h in hits])
    assert any('violet' in h.content.lower() for h in hits)
    api.close()
