from datetime import datetime, timezone

from scripts.experiments.webarena_full_chains import watcher
from scripts.experiments.webarena_shopping_rsi.artifacts import read, write


def test_watcher_counts_completed_and_blocked_chains_and_scores(tmp_path, accepted_chain):
    write(tmp_path / "manifest.json", {"tasks": [189], "chains_per_task": 2})
    accepted_chain(tmp_path/"task-189/chain-01", 1,
                   overrides={role: {"hard": None, "soft": 0.5} for role in watcher.CONDITIONS})
    folder = tmp_path/"task-189/chain-02"
    write(folder/"chain.json", {"status":"blocked", "reason":"Storefront timeout", "attempts":["reset"]})
    write(folder/"source_no_lessons/metrics.json", {"soft":0.5,"hard":None,"fuzzy":1,
                                                   "seconds":60,"rounds":2,"generated_tokens":40})
    write(tmp_path / "finished.json", {"completed": True})
    report = watcher.snapshot(tmp_path)
    assert report["counts"] == {"complete": 1, "blocked": 1, "tasks_blocked": 1, "actor_episodes": 6}
    assert report["arms"]["source_no_lessons"]["hard"]["n"] == 0
    assert report["arms"]["source_no_lessons"]["soft"] == {"n": 2, "mean": 0.5}
    assert report["pairs"]["tensor_lessons - text_lessons"]["fuzzy"] == {"n": 1, "mean": 0}
    assert watcher.terminal(report) == 1
    assert not watcher.verified_final(report)
    assert "reset" in watcher.render(tmp_path, report, 1, 120)


def test_watcher_waits_for_reconciled_final(tmp_path):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 1})
    write(tmp_path / "task-21/chain-01/chain.json", {"status": "complete"})
    write(tmp_path / "finished.json", {"completed": True})
    summary = watcher.snapshot(tmp_path)
    assert not watcher.verified_final(summary)
    event = watcher.next_update({"started": 5}, summary, 10)
    assert event[0] == "validated-verify"


def test_local_milestone_resets_time_and_supersedes_unsent_email(tmp_path, accepted_chain):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 10})
    write(tmp_path / "outbox/abandoned.json", {"title": "Legacy unsent message"})
    write(tmp_path / "outbox/sent.json", {"title": "Legacy sent message"})
    write(tmp_path / "mail/sent.json", {"message_id": "prior"})
    write(tmp_path / "watcher-state.json", {"started": 100, "last_sent": 100,
                                            "pending": {"key": "abandoned"}})
    watcher.tick(tmp_path, 1000)
    assert (tmp_path / "outbox/disabled/abandoned.json").is_file()
    assert not (tmp_path / "outbox/abandoned.json").exists()
    assert (tmp_path / "outbox/sent.json").is_file()
    accepted_chain(tmp_path/"task-21/chain-01", 1)
    watcher.tick(tmp_path, 1001)
    watcher.tick(tmp_path, 8200)
    assert sorted(p.name for p in (tmp_path / "updates").glob("*.md")) == ["validated-p10.md"]
    watcher.tick(tmp_path, 8201)
    assert sorted(p.name for p in (tmp_path / "updates").glob("*.md")) == ["t1001.md", "validated-p10.md"]
    state = read(tmp_path / "watcher-state.json")
    assert state["last_sent"] == 100 and state["delivery"] == "local-only" and "pending" not in state
    assert [p.name for p in (tmp_path / "mail").glob("*")] == ["sent.json"]


def test_watcher_coalesces_capacity_and_blocker_without_spamming(tmp_path):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 10})
    write(tmp_path / "capacity.json", {"status": "failed", "width": 10})
    write(tmp_path / "blocker.json", {"reason": "insufficient memory", "attempts": ["native recovery"], "continuing": False})
    summary = watcher.snapshot(tmp_path)
    state = {"started": 1000}
    key, _, changes = watcher.next_update(state, summary, 1001)
    assert "capacity" in key and "blocker" in key
    state.update(changes)
    assert watcher.next_update(state, summary, 1002) is None
    summary["blocker"]["reason"] = "authentication failed"
    assert "blocker" in watcher.next_update(state, summary, 1003)[0]


def test_watcher_alerts_on_sustained_runner_exit_despite_prior_continuing_blocker(tmp_path):
    write(tmp_path / "blocker.json", {"reason": "Task 21 blocked", "attempts": ["reset"], "continuing": True})
    state = {"started": 1}
    def observe(active_state, timestamp):
        summary = watcher.snapshot(tmp_path)
        watcher.check_runner(state, summary, {"ActiveState": active_state}, timestamp)
        return summary, watcher.next_update(state, summary, timestamp)
    _, (_, title, changes) = observe("active", 1)
    assert title == "Blocker"
    state.update(changes)
    for timestamp in (10, 11, 120):
        assert observe("failed", timestamp)[1] is None
    summary, (first_key, title, changes) = observe("failed", 190)
    assert title == "Controller outage"
    assert summary["outage"]["continuing"] is False
    assert summary["blocker"]["continuing"] is True
    assert "Pending blocker resolution" in watcher.render(tmp_path, summary, None, 190)
    state.update(changes)
    assert observe("failed", 196)[1] is None
    assert observe("active", 197)[1] is None
    assert "down_since" not in state
    assert observe("failed", 199)[1] is None
    _, (second_key, title, _) = observe("failed", 379)
    assert title == "Controller outage"
    assert second_key != first_key


def test_watcher_keeps_a_deliberate_global_pause_as_the_reported_cause(tmp_path):
    write(tmp_path / "blocker.json", {"reason": "capacity failed", "continuing": False})
    state = {"started": 1, "runner_seen_active": True, "down_since": 100}
    summary = watcher.snapshot(tmp_path)
    watcher.check_runner(state, summary, {"ActiveState": "inactive"}, 500)
    assert not summary.get("outage")
    assert watcher.next_update(state, summary, 500)[1] == "Blocker"


def test_login_failures_and_controller_rollup_share_one_alert(tmp_path):
    task = tmp_path / "task-21"
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 100})
    partial = 'TimeoutError: Locator.click: Timeout 90000ms exceeded. Waiting for button name="Sign In".'
    first = {"source_no_lessons": partial + " Waiting for click."}
    write(task / "chain-01/chain.json", {"status": "blocked", "reason": first, "scored_episodes": 0})
    summary = watcher.snapshot(tmp_path)
    key, title, _ = watcher.next_update({"started": 1}, summary, 2)
    assert key.startswith("tasks-") and title == "Blocked task 21"
    write(tmp_path / "watcher-state.json", {"started": 1, "last_sent": 2, "reported_blocks": [watcher.identity([21, str(first)])]})
    second = {"source_no_lessons": partial + " Waiting for navigation."}
    write(task / "chain-02/chain.json", {"status": "blocked", "reason": second, "scored_episodes": 0})
    write(tmp_path / "blocker.json", {"reason": "2 chain(s) blocked on task 21", "continuing": True})
    watcher.tick(tmp_path, 3)
    assert not (tmp_path / "outbox").exists()
    state = read(tmp_path / "watcher-state.json")
    assert watcher.chain_incident(21, second, 0) in state["reported_blocks"]
    write(task / "chain-03/chain.json", {"status": "blocked", "reason": "GPT scoring unavailable"})
    update = watcher.next_update(state, watcher.snapshot(tmp_path), 4)
    assert update[1] == "Blocked task 21"


def test_eta_starts_at_first_productive_source_and_requires_a_full_chain(tmp_path, accepted_chain):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 20})
    write(tmp_path / "watcher-state.json", {"started": 100, "run_started": 100, "last_sent": 100})
    failed = tmp_path / "task-21/chain-01"
    write(failed / "source_no_lessons/started.json", {"time": datetime.fromtimestamp(110, timezone.utc).isoformat()})
    (failed / "source_no_lessons/requests.jsonl").touch()
    write(failed / "chain.json", {"status": "blocked", "reason": "Login timed out"})
    state = read(tmp_path / "watcher-state.json")
    state["reported_blocks"] = [watcher.identity([21, "Login timed out"])]
    write(tmp_path / "watcher-state.json", state)
    watcher.tick(tmp_path, 500)
    assert "Awaiting a completed full chain" in (tmp_path / "STATUS.md").read_text()
    assert "run_started" not in read(tmp_path / "watcher-state.json")
    productive = tmp_path / "task-21/chain-02"
    write(productive / "source_no_lessons/started.json", {"time": datetime.fromtimestamp(550, timezone.utc).isoformat()})
    (productive / "source_no_lessons/requests.jsonl").write_text('{"output_tokens": 10}\n')
    watcher.tick(tmp_path, 560)
    assert read(tmp_path / "watcher-state.json")["run_started"] == 550
    assert "Awaiting a completed full chain" in (tmp_path / "STATUS.md").read_text()
    # Finish the two source files from the simulated open episode before building verified stages.
    (productive/"source_no_lessons/requests.jsonl").unlink()
    (productive/"source_no_lessons/started.json").unlink()
    (productive/"source_no_lessons").rmdir()
    accepted_chain(productive, 1)
    summary = watcher.snapshot(tmp_path)
    assert "about 19 min" in watcher.render(tmp_path, summary, 550, 610)


def test_a_resumed_controller_emits_one_recovery_report_per_receipt(tmp_path):
    state = {"started": 1000, "last_sent": 1100}
    for number, at in enumerate(("2026-12-02T01:55:00Z", "2026-12-02T04:10:00Z")):
        write(tmp_path / "recovery.json", {"at": at, "reason": "Actor output verified",
                                          "attempts": ["Real customer login"], "continuing": True})
        summary = watcher.snapshot(tmp_path)
        key, title, changes = watcher.next_update(state, summary, 1200 + number)
        assert title == "Recovery" and key.startswith("recovery-")
        page = watcher.render(tmp_path, summary, None, 1200 + number)
        assert "Actor output verified" in page and "TASK-SCORES.md" in page
        state.update(changes)
        assert watcher.next_update(state, summary, 1200 + number) is None


def test_continuous_retry_counts_only_verified_chains_and_groups_by_observed_judge(tmp_path, accepted_chain):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 10})
    write(tmp_path / "retry-policy.json", {"required_complete_chains_per_task": 10, "judge_model": "gpt-6.2-sol"})
    task = tmp_path / "task-21"
    accepted_chain(task / "chain-01", 0, {"rid": "native"})
    accepted_chain(task / "chain-02", 1, {"provider": "codex-chatgpt", "model": "gpt-6.2-sol"})
    accepted_chain(task / "chain-03", 1, {"model": "gpt-6.2-sol"})
    (task / "chain-03/no_lessons/gpt-fuzzy.json").unlink()
    old = {"status": "blocked", "at": "2026-12-02T10:00:00Z", "reason": "Previous reset failure"}
    write(task / "chain-01/blocker-history/1234/chain.json", old)
    write(task / "chain-04/chain.json", {"status": "blocked", "reason": "Current scorer failure"})
    write(tmp_path / "interrupted/task-21/chain-01/judge/1235/failure.json", {"reason": "Invalid parse"})
    interrupted = tmp_path / "interrupted/task-21/chain-01/judge/1235/requests.jsonl"
    interrupted.write_text('{"session":"native"}\n')
    write(task / "retry-state.json", {"attempts": 2, "complete_chains": [1, 2], "next_retry_at": 4000,
                                     "last_attempt_at": "2026-12-02T11:00:00Z"})
    s = watcher.snapshot(tmp_path)
    assert watcher.terminal(s) == 2 and s["incomplete"] == ["task-21/chain-03"]
    assert s["judge_chain_counts"]["gpt-6.2-sol"] == {"complete": 1, "unverified": 1}
    assert s["judge_cohorts"]["gpt-6.2-sol"]["arms"]["text_lessons"]["soft"] == {"n": 1, "mean": 1}
    assert s["judge_cohorts"]["MemT"]["arms"]["text_lessons"]["soft"] == {"n": 1, "mean": 0}
    assert s["archived_stage_failures"] == {"21": 1} and s["archived_judge_attempts"] == {"MemT": 1}
    assert s["history"]["21"][0]["reason"] == "Previous reset failure"
    status = watcher.render(tmp_path, s, None, 3000)
    for label in ("Validated complete chains | 2/10", "Archived blocker incidents | 1", "Blocked chains | 1",
                  "pre-extraction judge MemT", "pre-extraction judge gpt-6.2-sol", watcher.utc(4000)):
        assert label in status
    event = watcher.next_update({"started": 1000, "milestone": 40}, s, 1100)
    assert "validated-p20" in event[0] and event[2]["validated_milestone"] == 20
    write(tmp_path / "finished.json", {"completed": True})
    assert not watcher.verified_final(watcher.snapshot(tmp_path))


def test_old_blocked_final_is_not_reused_for_continuous_retry(tmp_path, accepted_chain):
    write(tmp_path / "manifest.json", {"tasks": [21], "chains_per_task": 1})
    write(tmp_path / "retry-policy.json", {"required_complete_chains_per_task": 1})
    write(tmp_path / "finished.json", {"completed": True})
    write(tmp_path / "watcher-state.json", {"started": 1, "final_sent": True, "milestone": 100})
    case = tmp_path / "task-21/chain-01"
    write(case / "chain.json", {"status": "blocked", "reason": "Reset failure"})
    assert not watcher.tick(tmp_path, 2)
    assert not (tmp_path / "WATCHER-FINAL.md").exists()
    assert not (tmp_path / "mail").exists() and not (tmp_path / "outbox").exists()
    accepted_chain(case, 1, {"model": "gpt-6.2-sol"})
    assert watcher.tick(tmp_path, 3)
    assert (tmp_path / "updates/validated-final.md").is_file()
    assert (tmp_path / "WATCHER-FINAL.md").is_file()
    assert not (tmp_path / "mail").exists() and not (tmp_path / "outbox").exists()


def test_per_task_means_and_paired_denominators_use_only_verified_slots_without_sidecar(tmp_path, accepted_chain):
    write(tmp_path/"manifest.json", {"tasks":[21,22,23], "chains_per_task":10})
    accepted_chain(tmp_path/"task-21/chain-01", 0, overrides={"text_lessons":{"hard":1, "soft":0.75, "rounds":4}})
    accepted_chain(tmp_path/"task-21/chain-02", 1, overrides={"no_lessons":{"hard":None}, "text_lessons":{"soft":0.5}})
    accepted_chain(tmp_path/"task-22/chain-01", 0)
    blocked = tmp_path/"task-21/chain-03"
    write(blocked/"chain.json", {"status":"blocked", "reason":"reset"})
    write(blocked/"text_lessons/metrics.json", {"hard":1,"soft":1})
    broken = accepted_chain(tmp_path/"task-21/chain-04", 1)
    (broken/"extractor/lessons.txt").write_bytes(b"changed")
    watcher.tick(tmp_path, 100)
    s = read(tmp_path/"watcher-summary.json")
    assert watcher.terminal(s) == 3 and s["repeats"] == 10
    tables = s["task_scores"]["21"]
    assert tables["arms"]["text_lessons"]["soft"] == {"mean":0.625,"n":2}
    assert tables["arms"]["text_lessons"]["rounds"] == {"mean":3,"n":2}
    pair = tables["pairs"]["text_lessons - no_lessons"]
    assert pair["hard"] == {"mean":1,"n":1} and pair["soft"] == {"mean":0.125,"n":2}
    assert s["task_scores"]["22"]["arms"]["text_lessons"]["soft"] == {"mean":0,"n":1}
    assert s["task_scores"]["23"]["arms"]["text_lessons"]["hard"] == {"mean":None,"n":0}
    assert "TASK-SCORES.md" in (tmp_path/"STATUS.md").read_text()
    body = (tmp_path/"TASK-SCORES.md").read_text()
    assert "Task 21 (2/10" in body and "0.625 (2)" in body and "0.125 (2)" in body
    assert "Task 23 (0/10" in body


def test_ten_validated_slots_publish_and_reopen_final_report_without_a_policy_file(tmp_path, accepted_chain):
    write(tmp_path/"manifest.json", {"tasks":[21], "chains_per_task":10})
    for slot in range(1, 11):
        accepted_chain(tmp_path/f"task-21/chain-{slot:02}", int(slot > 5))
    write(tmp_path/"finished.json", {"complete_chains":10})
    assert watcher.tick(tmp_path, 100)
    assert "](../TASK-SCORES.md)" in (tmp_path/"updates/validated-final.md").read_text()
    tables = read(tmp_path/"watcher-summary.json")["task_scores"]["21"]
    assert all(tables["arms"][role]["soft"] == {"mean":0.5, "n":10} for role in watcher.CONDITIONS)
    assert "TASK-SCORES.md" in (tmp_path/"WATCHER-FINAL.md").read_text()
    (tmp_path/"task-21/chain-01/source_no_lessons/started.json").write_text("{")
    assert not watcher.tick(tmp_path, 101)
    assert watcher.terminal(read(tmp_path/"watcher-summary.json")) == 9
    assert not (tmp_path/"WATCHER-FINAL.md").exists()
    assert len(list(tmp_path.glob("interrupted/final-reports/*/WATCHER-FINAL.md"))) == 1
