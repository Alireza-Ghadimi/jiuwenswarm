import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import requests

from scripts.experiments.webarena_parallel_chains.__main__ import intervals_overlap
from scripts.experiments.webarena_parallel_chains.proxy import storefront_proxy
from scripts.experiments.webarena_parallel_chains.worker import decode_lessons
from scripts.experiments.webarena_shopping_rsi.artifacts import canonical


def test_forwarding_keeps_canonical_origin_and_selects_physical_replica():
    class Replica(BaseHTTPRequestHandler):
        def do_GET(self):
            body = self.headers["Host"].encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self,*args):
            pass

    with ThreadingHTTPServer(("127.0.0.1",0),Replica) as site:
        thread = threading.Thread(target=site.serve_forever,daemon=True)
        thread.start()
        try:
            origin = "http://127.0.0.1:17872"
            with storefront_proxy(origin,site.server_port) as cfg:
                proxies = {"http":cfg["server"]}
                result = requests.get(origin+"/customer",proxies=proxies,timeout=5)
                assert result.status_code==200 and result.text=="127.0.0.1:17872"
                assert result.headers["X-Experiment-Replica"]==str(site.server_port)
                assert requests.get("http://other.invalid/",proxies=proxies,timeout=5).status_code==403
        finally:
            site.shutdown()
            thread.join()


def test_lossless_lesson_wrappers_keep_payload_and_order():
    lesson={"title":"Observe","content":"Read the result.","description":"After navigating"}
    expected=canonical([lesson])
    for data in (lesson,[json.dumps(lesson)],{"lessons":[lesson]},
                 {"response":json.dumps([lesson]),"error":""}):
        assert canonical(decode_lessons("```json\n"+json.dumps(data)+"\n```"))==expected
    with pytest.raises(ValueError):
        canonical(decode_lessons('{"error":"missing fields"}'))


def test_concurrent_generation_is_measured_from_request_intervals():
    def call(second,seconds):
        return {"time":f"2026-12-01T10:00:{second:02}+00:00","seconds":seconds,"rid":"test"}
    assert intervals_overlap([[call(0,6)],[call(1,3)],[call(2,8)]])==(3,2.0)
    assert intervals_overlap([[call(0,2)],[call(2,2)],[call(4,1)]])==(1,0)


def test_single_selected_task_report_uses_paired_denominator(tmp_path):
    from scripts.experiments.webarena_parallel_chains.__main__ import report
    from scripts.experiments.webarena_shopping_rsi.artifacts import read, write

    write(tmp_path / "manifest.json", {"tasks": [189], "chains_per_task": 2, "extractor_model": "gpt-6.2-sol"})
    for repeat, role, reward in [(1, "text_lessons", 0), (1, "tensor_lessons", 1), (2, "text_lessons", 1)]:
        folder = tmp_path / "task-189" / f"chain-{repeat:02}" / role
        write(folder / "complete.json", {})
        write(folder / "official_evaluation.json", {"status": "evaluated", "reward": reward})
        (folder / "requests.jsonl").touch()
    report(tmp_path)
    data = read(tmp_path / "summary.json")
    assert len(data["chains"]) == 2
    assert data["table"]["189"]["delta"]["tensor_lessons - text_lessons"] == {"n": 1, "mean": 1}
    assert "| 189 | 1 | +1.00 |" in (tmp_path / "REPORT.md").read_text()
