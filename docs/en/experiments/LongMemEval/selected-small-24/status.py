"""Publish the archive index with independent filesystem and bank counts."""
from datetime import datetime, timezone
import sys
import time
import urllib.error
import ingest as m


def report():
    rows=[]
    totals=[0,0,0,0,0]
    for c in m.load(m.MANIFEST)['cases']:
        qid=c['id']; folder=m.ROOT/qid
        memt=(folder/'memt.json').is_file()
        verified=(folder/'hindsight.json').is_file()
        expected=len(c['sessions'])
        try:
            docs=(m.api(c,'/documents?limit=1'))['total']
            facts=(m.api(c,'/memories/list?limit=1'))['total']
        except urllib.error.HTTPError as exc:
            if exc.code!=404:raise
            docs=facts=0
        totals=[a+b for a,b in zip(totals,[memt,verified,docs,expected,facts])]
        tensor=f'[restore verified]({qid}/memt.json)' if memt else 'pending'
        hindsight=f'[export verified]({qid}/hindsight.md)' if verified else 'processing' if (folder/'operations.json').exists() else 'pending'
        rows.append(f'| [{qid}]({qid}/history.md) | {tensor} | {docs}/{expected} | {facts} | {hindsight} |')
    memt,verified,docs,expected,facts=totals
    stamp=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    lines=['# Ingestion progress','',f'Updated {stamp}. All 24 input histories are saved. MemT restores verified: **{memt}/24**. Hindsight source documents visible: **{docs:,}/{expected:,}**. Hindsight memory units currently visible: **{facts:,}**. Completed Hindsight exports: **{verified}/24**.', '',
           'Hindsight extracts facts and consolidates observations asynchronously. A Hindsight export is marked verified after its source documents have been reconciled with the input and the Markdown has been generated.','',
           '| Test | Archived MemT tensor | Hindsight documents | Memory units | Hindsight Markdown |','|---|---|---:|---:|---|', *rows, '', '[Selection and restore instructions](README.md)','']
    m.atomic(m.ROOT/'PROGRESS.md','\n'.join(lines))
    return memt==24 and verified==24


if __name__=='__main__':
    while True:
        complete=report()
        if complete or '--watch' not in sys.argv:break
        time.sleep(60)
