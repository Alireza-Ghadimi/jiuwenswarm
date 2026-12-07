from pathlib import Path

from scripts.experiments.webarena_full_chains.run import next_task
from scripts.experiments.webarena_full_chains.scoring import evidence, requirements, snippet
from scripts.experiments.webarena_shopping_rsi.artifacts import append, system_text


def test_combined_outcome_preserves_each_distinct_requirement():
    spec = {"eval_types": ["url_match", "program_html"], "reference_url": "__SHOPPING__/cart",
            "program_html": [{"url": "last", "locator": "html", "required_contents": {"must_include": ["watch", "bag"]}}]}
    rules = requirements({"eval": spec})
    assert rules[0]["target"].endswith(":17872/cart")
    assert [r["reference"] for r in rules[1:]] == ["watch", "bag"]
    saved = snippet("preamble " * 1000 + "wrist watch present " + "x" * 5000,
                    {"must_include": ["watch"]})
    assert "wrist watch present" in saved


def test_outcome_evidence_is_blind_and_uses_submitted_answer(tmp_path: Path):
    task = {"intent": "How much?", "eval": {"eval_types": ["string_match"],
            "reference_answers": {"must_include": ["20"]}}}
    obs = {"chat_messages": [{"role": "assistant", "message": "$10"}], "url": "home", "axtree_txt": "20"}
    append(tmp_path / "trajectory.jsonl", {"observation": obs})
    append(tmp_path / "official_trace.jsonl", {"score": 1, "evaluator": "string_match"})
    data = evidence(tmp_path, task)
    assert data["submitted_answer"] == "$10"
    assert set(data) == {"requirements", "final_url", "intent", "submitted_answer"}


def test_tensor_arms_have_the_same_model_prompt_and_recovery_protects_completed_work():
    assert system_text("act", "experience_tensor", None) == system_text("act", "no_lessons", None)
    assert system_text("act", "tensor_lessons", None) == system_text("act", "experience_tensor", None)
    states = {21: {"started": True, "next_retry_at": 20}, 22: {"started": False}, 23: {"started": True}}
    assert next_task(states, True, 10) == 23
    assert next_task(states, False, 10) == 22
    assert next_task({21: states[21]}, False, 19) is None
    assert next_task({21: states[21]}, False, 20) == 21


def test_private_store_resumes_before_restore_and_can_park_between_episodes(monkeypatch, tmp_path: Path):
    from scripts.experiments.webarena_full_chains import store

    events = []
    monkeypatch.setattr(store, "qmp", lambda path, port, cmd: events.append((port, cmd)))
    monkeypatch.setattr(store.Store, "restore", lambda self: events.append((self.port, "restore")) or {"account_id": 27})
    site = store.LaneStore("http://127.0.0.1:17910", tmp_path / "qmp", tmp_path / "baseline")
    assert site.restore() == {"account_id": 27}
    site.pause()
    assert events == [(17910, "cont"), (17910, "restore"), (17910, "stop")]


def test_login_uses_the_customer_form_key_and_action():
    from scripts.experiments.webarena_full_chains.login import CustomerForm

    form = CustomerForm()
    form.feed('<form id="newsletter"><input name="form_key" value="other"></form>'
              '<form id="login-form" action="/customer/account/loginPost/">'
              '<input name="form_key" value="the-login-key"></form>')
    assert form.action == "/customer/account/loginPost/"
    assert form.form_key == "the-login-key"


def test_chain_routes_two_distinct_frozen_memories_to_their_paired_retries(tmp_path: Path, monkeypatch):
    from types import SimpleNamespace

    from scripts.experiments.webarena_full_chains.chain import Chain
    from scripts.experiments.webarena_shopping_rsi.artifacts import SOURCE, canonical, digest, stage, write

    roles = ["no_lessons", "text_lessons", "tensor_lessons", "experience_tensor"]
    items = [{"title":"Browse","description":"Find details","content":"Read the review."}]
    payload = canonical(items)
    chain = object.__new__(Chain)
    chain.case, chain.repeat, chain.lane, chain.task = tmp_path, 2, 4, {"task_id":21}
    chain.manifest = {"baseline_id":"baseline","tasks":[21],"retries":roles}
    chain.store = SimpleNamespace(check=lambda: {"baseline_id":"baseline"})
    chain.errors = {}
    calls = []

    def episode(role, text=None, receipt=None):
        calls.append((role, text, receipt))
        if role == SOURCE:
            stage(tmp_path/SOURCE, {}, False, lambda out: (out/"trajectory.jsonl").write_text("source observation\n"))
        return True

    def fixture_stage(name, inputs, operation):
        def save(folder):
            if name == "extractor":
                write(folder/"lessons.json", {"items":items})
                (folder/"lessons.txt").write_bytes(payload.encode())
            else:
                write(folder/"parsed.json", {"status":"failure"})
        stage(tmp_path/name, inputs, False, save)
        return True

    monkeypatch.setattr(chain, "episode", episode)
    monkeypatch.setattr(chain, "record", fixture_stage)
    monkeypatch.setattr(chain, "archive", lambda name, file, raw: (name, digest(file), raw))
    chain.run()
    assert [c[0] for c in calls] == [SOURCE, *roles[1:], roles[0]]
    assert calls[1][1:] == (payload,None)
    assert calls[2][1:] == (None, ("encoding",digest(tmp_path/"extractor/lessons.txt"),False))
    assert calls[3][1:] == (None, ("raw_experience",digest(tmp_path/SOURCE/"trajectory.jsonl"),True))
    assert calls[4][1:] == (None,None)


def test_initial_input_drift_releases_warmup_and_records_both_hashes(tmp_path):
    from scripts.experiments.webarena_full_chains.chain import Browser
    from scripts.experiments.webarena_shopping_rsi.artifacts import identity, read
    reference = tmp_path/"reference.json"
    released = []
    for name, tokens in [("source", [1, 2]), ("retry", [2, 3, 4])]:
        case = tmp_path/name
        case.mkdir()
        Browser(case, reference, 17910, name, lambda: released.append(name)).check_start(tokens)
    record = read(tmp_path/"retry/first_input.json")
    assert released == ["source", "retry"]
    assert record["matches_reference"] is False
    assert record["reference_hash"] == read(reference)["token_hash"] == identity([1, 2])
    assert record["token_hash"] == identity([2, 3, 4])


def test_fixed_slots_retry_beyond_two_waves_and_never_resample_completed_slots(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from scripts.experiments.webarena_full_chains import run
    from scripts.experiments.webarena_shopping_rsi.artifacts import read, write
    completed = set()
    visits = []
    now = [100.]
    monkeypatch.setattr(run.time, "time", lambda: now[0])
    monkeypatch.setattr(run.time, "sleep", lambda s: now.__setitem__(0, now[0]+s))
    monkeypatch.setattr(run, "is_complete", lambda folder, roles: folder in completed)
    def wave(ctx, jobs, timeout):
        slots = [job[1].parent for job in jobs]
        visits.append([str(p.relative_to(tmp_path)) for p in slots])
        for folder in slots:
            if folder.name == "chain-01" or folder.parent.name == "task-22" or len(visits) >= 5:
                completed.add(folder)
                write(folder/"chain.json", {"status": "complete"})
            else:
                write(folder/"chain.json", {"status": "blocked", "reason": "first input mismatch"})
        return [0]*len(slots)
    monkeypatch.setattr(run, "wave", wave)
    run.run_queue(tmp_path, {"chains_per_task": 2, "roles": []}, {21: {}, 22: {}}, None, None, None,
                  SimpleNamespace(Semaphore=lambda n: None), lambda *a, **k: None)
    assert visits[0] == ["task-21/chain-01", "task-21/chain-02"]
    assert visits[1] == ["task-22/chain-01", "task-22/chain-02"]
    assert visits[2:] == [["task-21/chain-02"]]*3
    assert len(list((tmp_path/"task-21/chain-02/blocker-history").glob("*/chain.json"))) == 3
    assert read(tmp_path/"finished.json")["complete_chains"] == 4


def test_completion_accepts_zero_and_explicitly_unavailable_hard_but_requires_both_gpt_receipts(tmp_path, accepted_chain):
    from scripts.experiments.webarena_full_chains.completion import is_complete
    from scripts.experiments.webarena_full_chains.protocol import ROLES as roles

    accepted_chain(tmp_path, overrides={roles[0]: {"hard": None}})
    assert is_complete(tmp_path, roles)
    (tmp_path/roles[-1]/"gpt-soft.json").unlink()
    assert not is_complete(tmp_path, roles)


def test_partial_extractor_resumes_saved_valid_response_without_second_model_call(tmp_path):
    from scripts.experiments.webarena_full_chains.recovery import restore_reply
    from scripts.experiments.webarena_shopping_rsi.artifacts import canonical, write
    old, out = tmp_path/"partial", tmp_path/"extractor"
    out.mkdir()
    items = [{"title":"Check", "description":"Inspect", "content":"Read the page."}]
    write(old/"parsed.json", items)
    assert restore_reply(old, out, {"intent":"Inspect the item"})
    assert (out/"lessons.txt").read_text() == canonical(items)


def test_uncertain_writer_is_reconciled_before_a_fresh_publication(tmp_path):
    from types import SimpleNamespace
    import pytest
    from scripts.experiments.webarena_full_chains.recovery import reconcile_writer
    from scripts.experiments.webarena_shopping_rsi.artifacts import digest, write
    old, out, document = tmp_path/"old", tmp_path/"new", tmp_path/"document"
    out.mkdir()
    document.write_text("original source")
    sha = digest(document)
    write(old/"started.json", {"inputs":{"document":sha, "tracked_writer":True}})
    write(old/"failure.json", {"uncertain":True})
    write(old/"publication_intent.json", {"session":"old", "snapshot":"shopping-full-test.safetensors",
                                          "epoch":"a", "document_sha256":sha})
    write(old/"uncertain_write.json", {"transaction":"tx"})
    model = SimpleNamespace(caps={"epoch":"a"}, state_dir=tmp_path,
                            client=SimpleNamespace(recover=lambda session: {"status":"pending","transaction":"tx"}))
    with pytest.raises(ValueError, match="unresolved"):
        reconcile_writer(model, old, out, document, True, "shopping-full-test")
    model.client.recover = lambda session: {"status":"aborted","transaction":"tx"}
    assert not reconcile_writer(model, old, out, document, True, "shopping-full-test")
    assert (out/"retired_writer.json").exists()


def test_lost_and_damaged_outputs_reopen_slot_and_invalidate_final(tmp_path, accepted_chain):
    from scripts.experiments.webarena_full_chains.completion import is_complete, polling_digest, reconcile_finished
    from scripts.experiments.webarena_full_chains.protocol import RETRIES, ROLES
    from scripts.experiments.webarena_full_chains.run import pending_slots
    from scripts.experiments.webarena_shopping_rsi.artifacts import read, write
    import os
    case = accepted_chain(tmp_path/"task-0/chain-01")
    marker = case/"raw_experience/complete.json"
    tensor = case/"raw_experience/experience.safetensors"
    # Exercise the periodic watcher's large-file hash cache and same-size replacement.
    from scripts.experiments.webarena_shopping_rsi.artifacts import digest
    tensor.write_bytes(b"x" * (1024*1024))
    receipt = read(marker)
    encoding = tensor.parent/"encoding_receipt.json"
    write(encoding, dict(read(encoding), sha256=digest(tensor)))
    receipt["outputs"][encoding.name] = digest(encoding)
    receipt["outputs"][tensor.name] = digest(tensor)
    write(marker, receipt)
    assert is_complete(case, ROLES, file_digest=polling_digest)
    stat = tensor.stat()
    tensor.write_bytes(b"y" * stat.st_size)
    os.utime(tensor, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert not is_complete(case, ROLES, file_digest=polling_digest)
    tensor.unlink()
    assert pending_slots(case.parent, ROLES, 1) == [1]
    del receipt["outputs"][tensor.name]
    write(marker, receipt)
    assert not is_complete(case, ROLES)
    write(tmp_path/"manifest.json", {"tasks": list(range(187)), "width": 10, "chains_per_task": 10,
                                     "roles": list(ROLES), "retries": list(RETRIES)})
    write(tmp_path/"finished.json", {"complete_chains": 1870})
    reconcile_finished(tmp_path)
    assert not (tmp_path/"finished.json").exists()
    assert len(list(tmp_path.glob("interrupted/final/*/finished.json"))) == 1
    assert (case/"extractor/lessons.txt").read_text() == "lesson fixture"


def test_new_chain_seal_detects_changes_to_post_episode_measurements(tmp_path, accepted_chain):
    from types import SimpleNamespace
    from scripts.experiments.webarena_full_chains.chain import Chain
    from scripts.experiments.webarena_full_chains.completion import is_complete
    from scripts.experiments.webarena_full_chains.protocol import ROLES
    from scripts.experiments.webarena_full_chains.recovery import archive_marker
    from scripts.experiments.webarena_shopping_rsi.artifacts import read, write
    case = accepted_chain(tmp_path)
    chain = object.__new__(Chain)
    chain.case, chain.manifest, chain.errors = case, {"roles": ROLES}, {}
    chain.model = SimpleNamespace(state_dir=tmp_path/"native")
    chain.score = lambda: None
    chain.finish()
    assert is_complete(case, ROLES)
    metrics = case/"source_no_lessons/metrics.json"
    write(metrics, dict(read(metrics), rounds=999))
    assert not is_complete(case, ROLES)
    archive_marker(case)
    chain.finish()
    assert read(case/"chain.json")["status"] == "blocked"


def test_three_slot_amendment_dispatches_six_unique_lanes_across_tasks(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from scripts.experiments.webarena_full_chains import run
    from scripts.experiments.webarena_shopping_rsi.artifacts import digest, read, write

    manifest = {"roles": [], "chains_per_task": 10, "width": 10}
    write(tmp_path/"manifest.json", manifest)
    write(tmp_path/"schedule-amendment.json", {"chains_per_task": 3, "max_active_chains": 6,
          "manifest_sha256": digest(tmp_path/"manifest.json")})
    completed = set()
    monkeypatch.setattr(run, "is_complete", lambda folder, roles: folder in completed)
    visits = []
    def wave(ctx, jobs, timeout):
        assignments = [(job[-1][5], job[-1][6], job[-1][-1]) for job in jobs]
        visits.append(assignments)
        completed.update(job[1].parent for job in jobs)
        return [0]*len(jobs)
    monkeypatch.setattr(run, "wave", wave)
    tasks = {tid: tid for tid in (21, 22, 23)}
    run.run_queue(tmp_path, manifest, tasks, None, None, None,
                  SimpleNamespace(Semaphore=lambda n: None), lambda *args, **kwargs: None)
    assert visits[0] == [(21, 1, 0), (21, 2, 1), (21, 3, 2), (22, 1, 3), (22, 2, 4), (22, 3, 5)]
    assert visits[1] == [(23, 1, 0), (23, 2, 1), (23, 3, 2)]
    assert read(tmp_path/"finished.json")["complete_chains"] == 9
