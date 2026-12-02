"""Ten simultaneous live browsers, isolated customer data, and read-only native generation."""
import json
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from ..webarena_parallel_chains.proxy import storefront_proxy
from ..webarena_shopping_rsi.artifacts import identity, now, read, write
from .store import LaneStore


def meet(directory, stage, lane, data, timeout=900):
    write(directory/f"{stage}-{lane}.json", data)
    end = time.monotonic() + timeout
    while len(list(directory.glob(f"{stage}-*.json"))) < 10:
        if list(directory.glob("error-*.json")) or time.monotonic() > end:
            raise TimeoutError(f"Capacity barrier interrupted at {stage}")
        time.sleep(.25)


def probe(root, directory, lane, model, slots):
    port = 17910 + lane
    guest = root/"guests"/str(lane)
    store = LaneStore(f"http://127.0.0.1:{port}",guest/"qmp",guest/"baseline.json")
    folder = directory/f"probe-{lane}"
    folder.mkdir()
    marker = f"WAFullCapacity{directory.name}"
    try:
        with slots:
            reset = store.restore()
            store.pause()
        meet(directory,"reset",lane,reset)
        if lane == 0:
            store.resume()
            with store.customer() as client:
                customer = store.state(store.profile(client))
                assert customer["firstname"] != marker
                customer["firstname"] = marker
                client.put(store.url+"/rest/V1/customers/me",json={"customer":customer},timeout=90).raise_for_status()
            write(directory/"canary.json",{"at":now()})
        until = time.monotonic()+180
        while not (directory/"canary.json").exists():
            if time.monotonic()>until or list(directory.glob("error-*.json")): raise TimeoutError("Canary unavailable")
            time.sleep(.2)
        store.resume()
        with store.customer() as client:
            profile = store.profile(client)
        if (profile["firstname"] == marker) != (lane==0):
            raise ValueError("Cross-replica customer mutation detected")
        meet(directory,"isolated",lane,{"canary_visible":lane==0})
        if lane == 0:
            store.restore()
        with store.customer() as client:
            auth = client.headers["Authorization"]
        origin = "http://127.0.0.1:17872"
        with storefront_proxy(origin,port) as proxy, sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True,proxy=proxy)
            try:
                page = browser.new_page(proxy=proxy)
                page.goto(origin+"/robots.txt",timeout=180000)
                evidence = page.evaluate("""async token => {
                    const r = await fetch('/rest/V1/customers/me',{headers:{Authorization:token}});
                    return {status:r.status,id:(await r.json()).id,replica:r.headers.get('X-Experiment-Replica')};
                }""",auth)
                if evidence != {"status":200,"id":reset["account_id"],"replica":str(port)}:
                    raise ValueError("Browser route or account failed capacity verification")
                with model.reader(folder,True) as session:
                    meet(directory,"ready",lane,{"at":now(),"pid":os.getpid(),"session":session.id,"port":port})
                    messages = [{"role":"user","content":"Read these product labels. "+"ordinary product listing. "*850+
                                 " Return just the word ready."}]
                    model.query(session,messages,24,0.7,42,folder/"requests.jsonl")
            finally:
                browser.close()
        write(directory/f"passed-{lane}.json",{"at":now()})
    except Exception as exc:
        write(directory/f"error-{lane}.json",{"reason":f"{type(exc).__name__}: {str(exc)[:450]}"})
        raise
    finally:
        store.pause()
