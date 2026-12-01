"""Behavioral boundaries of the isolated Shopping experiment."""
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from scripts.experiments.webarena_shopping_rsi import __main__ as runner
from scripts.experiments.webarena_shopping_rsi.artifacts import (
    ARMS, SOURCE, canonical, digest, read, select_tasks, stage, system_text, write,
)
from scripts.experiments.webarena_shopping_rsi.lessons import judgment, structured
from scripts.experiments.webarena_shopping_rsi.native import Model


def test_paired_payload_and_selection():
    bundle = canonical([{"title": "  First", "description": "When filtered", "content": "Check.\n\nThen read."}])
    assert bundle == "Title:   First\nDescription: When filtered\nContent: Check.\n\nThen read.\n"
    neutral = system_text("Base", SOURCE, None)
    assert system_text("Base", ARMS[1], bundle) == neutral + "\n\n" + bundle
    for arm in (ARMS[0], ARMS[2]):
        assert system_text("Base", arm, bundle) == neutral
    catalog = [{"task_id": i, "intent_template_id": i//2, "sites": ["shopping"]} for i in range(6)]
    catalog.append({"task_id": 6, "sites": ["shopping_admin"]})
    eligible, selected = select_tasks(catalog[::-1], None)
    assert len(eligible) == 6 and [t["task_id"] for t in selected] == [0,2,4]
    with pytest.raises(ValueError):
        select_tasks(catalog,[6])


@pytest.mark.parametrize("values", [[], [{}], [{"title": "x", "content": " "}] * 4, None])
def test_invalid_lessons(values):
    with pytest.raises(ValueError):
        canonical(values)


def test_bad_judgment():
    with pytest.raises(ValueError):
        judgment({"status": True, "explanation": "Passed"})


def test_resume_requires_matching_inputs_and_outputs(tmp_path):
    out = tmp_path/"source"
    def operation(folder):
        write(folder/"result.json", {"reward": 0})
    receipt = stage(out, {"seed":1}, False, operation)
    assert stage(out, {"seed":1}, True, lambda _: pytest.fail("Duplicate call")) == receipt
    with pytest.raises(ValueError, match="Input identity"):
        stage(out, {"seed":2}, True, operation)
    write(out/"result.json",{"reward":1})
    with pytest.raises(ValueError, match="Output hash"):
        stage(out, {"seed":1}, True, operation)


def test_partial_write_never_replayed(tmp_path):
    def interrupted(_):
        raise TimeoutError("Lost acknowledgement")
    with pytest.raises(TimeoutError):
        stage(tmp_path/"encode",{},False,interrupted)
    with pytest.raises(ValueError,match="Partial"):
        stage(tmp_path/"encode",{},True,lambda _:pytest.fail("Replayed uncertain write"))


def test_pipeline_allows_only_one_repair(tmp_path):
    calls = []
    @contextmanager
    def reader(folder, reading):
        assert not reading
        yield object()
    def query(session, messages, out, temperature, seed, log):
        calls.append((session,out,temperature))
        return "not JSON"
    model = SimpleNamespace(reader=reader, query=query)
    with pytest.raises(ValueError,match="after one formatting repair"):
        structured(model,tmp_path,"system","observable","judge",1)
    assert len(calls) == 2 and calls[0] == calls[1]


def test_episode_reset_evaluation_order(tmp_path, monkeypatch):
    sequence = []
    def restore():
        sequence.append("reset")
        return {"verified":True}
    @contextmanager
    def reader(out, reading, receipt):
        sequence.append((reading,receipt))
        yield object()
    def episode(harness, model, session, out, task, arm, payload, seed, args, expected_start):
        sequence.append((arm,payload))
        write(out/"result.json",{"termination":"parser_exhausted"})
        sequence.append("evaluate")
    monkeypatch.setattr(runner.harness,"episode",episode)
    for arm in (SOURCE,*ARMS):
        runner.execute_episode(SimpleNamespace(reader=reader),SimpleNamespace(restore=restore),None,
                               tmp_path/arm,{},arm,"lesson","snapshot",1,SimpleNamespace(episode_timeout=30))
    assert sequence == [event for arm in (SOURCE,*ARMS) for event in
                        ("reset",(True,"snapshot" if arm == "tensor_lessons" else None),
                         (arm,"lesson" if arm == "text_lessons" else None),"evaluate")]
    def bad_reset():
        raise ValueError("DB differs")
    with pytest.raises(ValueError,match="DB differs"):
        runner.execute_episode(None,SimpleNamespace(restore=bad_reset),None,tmp_path,{},SOURCE,None,None,1,
                               SimpleNamespace(episode_timeout=10))


def test_writer_checks_pending_history_before_export(tmp_path):
    model = object.__new__(Model)
    calls = []
    class ContaminatedWriter:
        messages = []
        def ingest(self, document):
            calls.append(document)
            self.messages = ["pending transcript"]
    @contextmanager
    def session():
        yield ContaminatedWriter()
    model.session = session
    model.status = lambda _: {"has_memory":False, "uncommitted_turns":0}
    with pytest.raises(ValueError,match="Pending history"):
        model.encode("whole bundle",tmp_path,"test")
    assert calls == ["whole bundle"]


def test_stateless_queries_forward_the_exact_token_ids_once(tmp_path):
    model = object.__new__(Model)
    model.prefill, model.context = 4,8
    role_inputs = []
    queries = []
    def format_prompt(messages, thinking):
        role_inputs.append(messages)
        return [1,2,3,4]
    def query(session, ids, *, max_new_tokens, sampling):
        queries.append((session,ids,sampling["sampling_seed"]))
        return {"output_ids":[7],"meta_info":{"id":"memt|s|query|nonce","finish_reason":{"type":"stop"}}}
    model.fmt = SimpleNamespace(prompt=format_prompt)
    model.parser = SimpleNamespace(parse=lambda *args, **kwargs: ("action",[],{}))
    model.client = SimpleNamespace(query=query)
    messages = [{"role":"system","content":"Base"},{"role":"user","content":"one prior action"}]
    session = SimpleNamespace(id="s")
    assert model.query(session,messages,4,0.7,42,tmp_path/"requests.jsonl") == "action"
    assert role_inputs == [messages] and queries == [("s",[1,2,3,4],42)]
    with pytest.raises(ValueError,match="context/prefill"):
        model.query(session,messages,5,0.7,42,tmp_path/"requests.jsonl")
    assert len(queries) == 1


@pytest.mark.parametrize("missing", [True,False])
def test_tensor_reader_rejects_missing_or_mismatched_snapshot(tmp_path,missing):
    @contextmanager
    def session():
        yield SimpleNamespace(messages=[])
    model = object.__new__(Model)
    model.session, model.status = session, lambda _: {"has_memory":False}
    model.state_dir, model.identity = tmp_path, "checkpoint"
    receipt = {"native":{"path":"missing.safetensors"},"checkpoint_identity":"checkpoint" if missing else "different",
               "sha256":"unexpected"}
    with pytest.raises((ValueError,FileNotFoundError)):
        with model.reader(tmp_path,True,receipt):
            pytest.fail("Fallback tensor reader")


@pytest.mark.parametrize("raw_experience", [False, True])
def test_encode_one_document_in_fresh_sessions(tmp_path, raw_experience):
    import numpy
    from safetensors.numpy import save_file

    events = []
    native = tmp_path/"native"
    native.mkdir()
    model = object.__new__(Model)
    model.state_dir, model.identity = native, "id"
    model.fmt = SimpleNamespace(encoding="fmt", document=lambda value: list(value.encode()))
    model.caps = {"chunk_tokens":2048}
    class Session:
        def __init__(self):
            self.id = str(len(events))
            self.messages = []
            self.loaded = False
        def ingest(self, text):
            events.append(("ingest",self.id,text))
            self.loaded = True
        def save_state(self, name):
            assert not self.messages and self.loaded
            save_file({"memory.0":numpy.ones((3,),dtype=numpy.float32)},native/name)
            events.append(("save",self.id))
            return {"publication":"published","path":name}
        def load_state(self,name):
            assert not self.messages and not self.loaded and (native/name).is_file()
            self.loaded = True
            events.append(("load",self.id))
    @contextmanager
    def session():
        instance = Session()
        events.append(("create",instance.id))
        yield instance
        events.append(("close",instance.id))
    model.session = session
    model.status = lambda s: {"has_memory":s.loaded,"memory_read":True,"uncommitted_turns":0}
    model.encode("all three fields", tmp_path, "fixture", raw_experience=raw_experience)
    receipt = read(tmp_path/"encoding_receipt.json")
    assert [e[0] for e in events] == ["create","ingest","save","close","create","load","close"]
    assert events[1][2] == "all three fields"
    assert receipt["writer"] != receipt["verifier"]
    assert receipt["sha256"] == digest(tmp_path / ("experience.safetensors" if raw_experience else "lesson.safetensors"))


def test_structured_prompt_roles_keep_source_and_official_scores_out_of_retries():
    base = "Respond in English."
    prior = "SOURCE-ONLY TRAJECTORY"
    history = "CURRENT TASK HISTORY"
    payload = canonical([{"title":"Inspect","description":"Use the filter.","content":"Confirm the result count."}])
    for arm in (SOURCE,*ARMS):
        messages = [system_text(base,arm,payload),history]
        assert prior not in "".join(messages)
        assert "".join(messages).count(history) == 1
        assert (payload in messages[0]) == (arm == "text_lessons")


@pytest.mark.filterwarnings("ignore:PEP 484 type hint:Warning:beartype")
def test_pinned_generic_prompt_and_browser_action_parser(tmp_path):
    from pathlib import Path
    pytest.importorskip("browsergym.core")
    checkout = Path.home()/"Documents/WebArenaShopping-RSI/deps/reasoning-bank"
    if not checkout.exists():
        pytest.skip("Pinned companion checkout is optional for unit tests")
    from scripts.experiments.webarena_shopping_rsi.harness import runtime
    upstream = runtime(checkout,tmp_path,"http://127.0.0.1:17872")
    flags = upstream.dp.Flags(use_ax_tree=True, use_html=False, use_screenshot=False,
                              use_history=True, use_action_history=True, enable_chat=True)
    obs = {"goal":"Read the list","chat_messages":[{"role":"user","message":"Read the list"}],
           "axtree_txt":"[1] button 'Filter'","pruned_html":"","last_action_error":""}
    prompt = upstream.dp.MainPrompt([obs,obs],["click('old-bid')"],[None],[None],flags)
    assert prompt.prompt.count("click('old-bid')") == 1
    assert prompt._parse_answer("<action>click('1')</action>")["action"] == "click('1')"
    with pytest.raises(upstream.dp.ParseError):
        prompt._parse_answer("<action>unrelated_tool('1')</action>")
