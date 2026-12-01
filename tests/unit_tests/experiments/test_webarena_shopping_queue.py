from pathlib import Path

from scripts.experiments.webarena_shopping_queue import mail
from scripts.experiments.webarena_shopping_queue.run import counts, recover
from scripts.experiments.webarena_shopping_rsi.artifacts import read, write


def test_interrupted_navigation_is_retained_before_infrastructure_retry(tmp_path):
    folder=tmp_path/"source/47"
    write(folder/"failure.json",{"type":"TimeoutError","message":"Navigation timed out"})
    ok,_=recover(folder,tmp_path)
    assert ok and not folder.exists()
    assert len(list((tmp_path/"interrupted/source/47").glob("*/failure.json")))==1


def test_completed_or_uncertain_stage_is_never_replayed(tmp_path):
    for sub,file in (("source/21","complete.json"),("snapshots/21","uncertain_write.json"),
                     ("lessons/47/extractor","parsed.json"),("retries/47/text_lessons/1","result.json")):
        folder=tmp_path/sub
        write(folder/file,{})
        assert not recover(folder,tmp_path)[0]
        assert (folder/file).is_file()


def test_proxy_model_format_failure_and_previous_raw_response_are_frozen(tmp_path):
    folder=tmp_path/"lessons/21/extractor"
    write(folder/"failure.json",{"type":"ValueError","message":"Invalid extractor after one formatting repair"})
    assert not recover(folder,tmp_path)[0]
    write(folder/"failure.json",{"type":"TimeoutError","message":"Connection timed out"})
    (folder/"raw-0.txt").write_text('[]')
    assert not recover(folder,tmp_path)[0]


def test_processed_count_keeps_blocked_tasks_and_eta_excludes_them(tmp_path):
    for tid,status,seconds in [(21,"complete",0),(47,"complete",120),(96,"blocked",500)]:
        write(tmp_path/"cases"/f"{tid}.json",dict(task=tid,status=status,seconds=seconds))
    summary=counts(tmp_path)
    assert (summary["complete"],summary["blocked"],summary["remaining"])==(2,1,184)
    assert summary["estimated_hours_remaining"]==120*184/3600


def test_milestone_email_is_frozen_and_retryable(tmp_path,monkeypatch):
    for title in ("original","changed"):
        mail.enqueue(tmp_path,"p25",title,"initial report","benchmark@example.org")
    delivered=[]
    def deliver(root,**event):
        receipt=root/"mail"/(event["key"]+".json")
        if not receipt.exists():
            delivered.append(event)
            write(receipt,{"message_id":"verified"})
    monkeypatch.setattr(mail,"deliver",deliver)
    mail.flush(tmp_path)
    mail.flush(tmp_path)
    assert [e["title"] for e in delivered]==["original"]
    assert read(tmp_path/"mail/p25.json")["message_id"]=="verified"
