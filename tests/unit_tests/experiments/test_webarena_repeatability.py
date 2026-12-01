from types import SimpleNamespace

import pytest

from scripts.experiments.webarena_shopping_rsi.repeatability import BrowserControl, relabel


def test_labels_survive_live_id_changes_and_distinguish_duplicate_links():
    first = "RootWebArea 'Product'\n\t[30] link 'Reviews'\n\t[40] link 'Reviews'"
    second = first.replace("[30]", "[90]").replace("[40]", "[80]")
    a, first_map, known = relabel(first, {})
    b, second_map, _ = relabel(second, known)
    assert a == b
    assert first_map == {"1": "30", "2": "40"}
    assert second_map == {"1": "90", "2": "80"}
    changed = second.replace("[90] link", "[65] link 'Back'\n\t[90] link")
    _, third_map, _ = relabel(changed, known)
    assert third_map == {"3": "65", "1": "90", "2": "80"}


def test_mapping_translates_only_bid_arguments(tmp_path):
    control = BrowserControl(tmp_path, tmp_path/"reference.json")
    control.mapping = {"1":"16", "2":"29"}
    convert = control.action_mapping(lambda code:code)
    assert convert("fill(bid='2', value='1')") == "fill(bid='29', value='1')"
    assert convert("drag_and_drop('2','1')") == "drag_and_drop('29', '16')"
    assert convert("send_msg_to_user('2')") == "send_msg_to_user('2')"
    with pytest.raises(ValueError, match="absent"):
        convert("click('16')")


def test_settle_uses_final_mapping_and_enforces_exact_first_tokens(tmp_path):
    trees = iter(["[9] link 'Pending'", "[24] link 'Ready'", "[27] link 'Ready'", "[61] link 'Ready'"])
    page = SimpleNamespace(evaluate=lambda expression:True, wait_for_function=lambda *a,**kw:None, wait_for_timeout=lambda ms:None)
    env = SimpleNamespace(page=page, _get_obs=lambda:{"axtree_txt":next(trees),"last_action_error":"","url":"http://local"})
    agent = SimpleNamespace(obs_preprocessor=lambda raw:raw)
    c = BrowserControl(tmp_path,tmp_path/"reference.json")
    assert c.observe(env,agent)["axtree_txt"] == "[1] link 'Ready'"
    assert c.mapping == {"1":"61"}
    c.check_start((1,2))
    c.check_start((1,2))
    with pytest.raises(ValueError, match="differs"):
        c.check_start((1,3))
