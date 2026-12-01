"""Control browser observations and measure ten independent no-lesson episodes."""
import argparse
import collections
import fcntl
import inspect
import os
import re
import statistics
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from . import harness
from .__main__ import deadline
from .artifacts import append, digest, identity, now, read, records, stage, verify, write
from .native import Model
from .reset import Store
from ..webarena_shopping_queue.worker import setup_timeout

# Read only browser state available to the authenticated Magento frontend.
HYDRATE = """() => {
    const data = require('Magento_Customer/js/customer-data');
    return new Promise((resolve, reject) => {
        data.reload(['customer', 'cart'], false).done(() => resolve(true))
            .fail(() => reject(new Error('Magento customer sections failed to load')));
    });
}"""
READY = """() => {
    if (document.readyState !== 'complete' || !window.jQuery || jQuery.active ||
        !window.require || !require.defined('Magento_Customer/js/customer-data') ||
        jQuery('.loading-mask:visible').length) return false;
    const data = require('Magento_Customer/js/customer-data');
    if (!data.get('customer')().firstname || data.get('cart')().summary_count == null) return false;
    if (document.body.classList.contains('catalog-product-view')) {
        if (!document.querySelector('h1.page-title') || !document.querySelector('.product-info-main')) return false;
        const reviews = document.querySelector('#product-review-container');
        if (reviews && jQuery('#reviews').is(':visible') &&
            jQuery('.reviews-actions .view').length && !reviews.children.length) return false;
    }
    return true;
}"""
NODE = re.compile(r"^(\s*)\[([^\]]+)\] (.*)$")
NAME = re.compile(r"""^[^\s,]+(?: (?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"))?""")


def relabel(tree: str, previous: dict) -> tuple[str, dict, dict]:
    """Name nodes by ancestry, role, accessible name and sibling occurrence."""
    known = previous.copy()
    mapping = {}
    inverse = {}
    path = []
    counts = collections.Counter()
    lines = []
    for line in tree.splitlines():
        match = NODE.match(line)
        body = match[3] if match else line.lstrip()
        depth = len(line) - len(line.lstrip())
        while path and path[-1][0] >= depth:
            path.pop()
        parent = path[-1][1] if path else ()
        label = NAME.match(body)
        key = (parent, label[0] if label else body)
        counts[key] += 1
        key = (*key, counts[key])
        path.append((depth, key))
        if match:
            real = match[2]
            if real not in inverse:
                if key not in known:
                    known[key] = str(len(known) + 1)
                alias = known[key]
                inverse[real] = alias
                mapping[alias] = real
            line = f"{match[1]}[{inverse[real]}] {body}"
        lines.append(line)
    return "\n".join(lines), mapping, known


class BrowserControl:
    def __init__(self, folder: Path, reference: Path):
        self.folder = folder
        self.reference = reference
        self.known = {}
        self.mapping = {}
        self.index = 0

    def action_mapping(self, original):
        from browsergym.core.action import functions
        from browsergym.core.action.parsers import NamedArgument, highlevel_action_parser

        def translate(action):
            calls = sum(highlevel_action_parser.search_string(action).as_list(), [])
            translated = []
            for name, arguments in calls:
                function = getattr(functions, name, None)
                if function is None:
                    raise ValueError(f"Unknown BrowserGym action {name}")
                params = list(inspect.signature(function).parameters)
                rendered = []
                for index, arg in enumerate(arguments):
                    keyword = isinstance(arg, NamedArgument)
                    param = arg.name if keyword else params[index]
                    value = arg.value if keyword else arg
                    if param in ("bid", "from_bid", "to_bid"):
                        if str(value) not in self.mapping:
                            raise ValueError(f"Element [{value}] is absent from the current observation")
                        value = self.mapping[str(value)]
                    rendered.append((param + "=" if keyword else "") + repr(value))
                translated.append(f"{name}({', '.join(rendered)})")
            live = "\n".join(translated)
            append(self.folder/"action_mapping.jsonl", {"canonical": action, "live": live})
            return original(live)
        return translate

    def observe(self, env, agent):
        start = time.monotonic()
        previous = None
        consecutive = 0
        samples = 0
        if self.index == 0:
            env.page.wait_for_function("() => window.require?.defined?.('Magento_Customer/js/customer-data')",
                                       polling=250, timeout=90000)
            env.page.evaluate(HYDRATE)
        while time.monotonic()-start < 90:
            remaining = max(1, int((90-(time.monotonic()-start))*1000))
            env.page.wait_for_function(READY, polling=250, timeout=remaining)
            obs = agent.obs_preprocessor(env._get_obs())
            raw = obs["axtree_txt"]
            tree, mapping, known = relabel(raw, self.known)
            signature = identity([obs["url"],tree])
            consecutive = consecutive + 1 if signature == previous else 1
            previous = signature
            samples += 1
            if consecutive >= 3:
                obs["axtree_txt"] = tree
                # BrowserGym locator errors can contain live IDs from the preceding action.
                reverse = {v:k for k,v in self.mapping.items()}
                obs["last_action_error"] = re.sub(r"""get_by_test_id\((['"])(.*?)\1\)""",
                    lambda m: f"get_by_test_id({m[1]}{reverse.get(m[2],m[2])}{m[1]})", obs["last_action_error"])
                self.mapping, self.known = mapping, known
                append(self.folder/"observations.jsonl", {"observation":self.index,"url":obs["url"],
                       "signature":signature,"raw_tree_hash":identity(raw),"alias_to_live":mapping,
                       "samples":samples,"seconds":time.monotonic()-start})
                self.index += 1
                return obs
            env.page.wait_for_timeout(500)
        raise TimeoutError("Magento accessibility tree did not settle")

    def check_start(self, tokens):
        actual = identity(list(tokens))
        write(self.folder/"first_input.json", {"token_hash":actual, "tokens":len(tokens)})
        if self.reference.exists():
            if read(self.reference)["token_hash"] != actual:
                raise ValueError("First model input differs from the frozen reference before inference")
        else:
            write(self.reference, {"token_hash":actual,"tokens":len(tokens)})


def run(root: Path, tid: int = 26, temperature: float | None = None):
    base = root.parent/"full-01"
    full = read(base/"manifest.json")
    args = SimpleNamespace(**full["settings"])
    if temperature is not None:
        args.temperature = temperature
    rb = Path(args.reasoning_bank)
    task = next(t for t in read(rb/"third_party/webarena/test.raw.json") if t["task_id"] == tid and t["sites"] == ["shopping"])
    config = {"task":tid,"intent":task["intent"],"prior_no_lesson_scores": {
                  arm:read(path/"official_evaluation.json")["reward"] for arm,path in (
                      ("source",base/"source"/str(tid)),("retry",base/"retries"/str(tid)/"no_lessons"/"1"))
                  if (path/"official_evaluation.json").exists()},
              "condition":"no_lessons","repeats":10,"temperature":args.temperature,"top_p":1.0,"seed":42,
              "steps":args.steps,"actor_tokens":args.actor_tokens,"checkpoint":full["checkpoint_identity"],
              "baseline":full["baseline_id"],"full_manifest":digest(base/"manifest.json"),
              "runner":digest(Path(__file__)),"harness":digest(Path(harness.__file__))}
    root.mkdir(parents=True,exist_ok=True)
    with (Path(args.qmp).parent/"experiment.lock").open("a") as lock, tempfile.TemporaryDirectory() as tmp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (root/"manifest.json").exists() and config != read(root/"manifest.json"):
            raise ValueError("Diagnostic settings changed")
        write(root/"manifest.json",config)
        model = Model(args.memt_url,Path(args.checkpoint),Path(args.state_dir),args.request_timeout)
        site = Store(args.shopping_url,Path(args.qmp),Path(args.baseline))
        if model.identity != config["checkpoint"] or site.check()["baseline_id"] != config["baseline"]:
            raise ValueError("Diagnostic checkpoint or baseline identity differs")
        integration = harness.runtime(rb,Path(tmp),args.shopping_url)
        setup_timeout(integration)
        for index in range(1,11):
            folder = root/f"run-{index:02}"
            def attempt(out):
                with deadline(args.episode_timeout):
                    write(out/"reset_receipt.json",site.restore())
                    with model.reader(out,True) as session:
                        harness.episode(integration,model,session,out,task,"no_lessons",None,42,args,
                            control=BrowserControl(out,root/"reference.json"))
            try:
                stage(folder,{"config":identity(config),"repeat":index},True,attempt)
            except Exception as exc:
                print(f"Run {index}: {type(exc).__name__}: {exc}", flush=True)
            else:
                print(f"Run {index} complete",flush=True)
            summarize(root)


def summarize(root: Path):
    rows = []
    traces = []
    for folder in sorted(root.glob("run-*")):
        if not (folder/"complete.json").exists():
            rows.append({"run":folder.name,"status":"incomplete",
                         "error":read(folder/"failure.json") if (folder/"failure.json").exists() else None})
            continue
        verify(folder)
        requests = records(folder/"requests.jsonl")
        trajectory = records(folder/"trajectory.jsonl")
        actions = [e["action"] for e in trajectory if "action" in e]
        state = read(folder/"memory_audit.json")
        result = read(folder/"result.json")
        scores = read(folder/"official_evaluation.json")
        obs = records(folder/"observations.jsonl")
        trace = {"observations":[e["signature"] for e in obs],
                 "inputs":[identity(e["input_ids"]) for e in requests],
                 "outputs":[identity(e["output_ids"]) for e in requests],"actions":actions}
        traces.append(trace)
        rows.append({"run":folder.name,"status":"complete","score":scores["reward"],"steps":result["steps"],
                     "actions":actions,"termination":result["termination"],"repairs":result["parser_repairs"],
                     "trace":trace,"empty_and_unchanged":state["empty_export"] and state["unchanged_flags"]})
    scores = [r["score"] for r in rows if r.get("score") is not None]
    unique = {k:len({identity(t[k]) for t in traces}) for k in ("observations","inputs","outputs","actions")}
    divergence = {}
    if traces:
        for key in unique:
            divergence[key] = next((i+1 for i in range(max(len(t[key]) for t in traces))
                                    if len({identity(t[key][i]) if i<len(t[key]) else None for t in traces})>1),None)
    doc = {"updated":now(),"rows":rows,"scored":len(scores),"mean":statistics.mean(scores) if scores else None,
           "sample_sd":statistics.stdev(scores) if len(scores)>1 else None,"unique_sequences":unique,
           "first_difference_one_based":divergence}
    write(root/"summary.json",doc)
    config = read(root/"manifest.json")
    lines = [f"# Task {config['task']} repeatability smoke test","",f"Actor temperature {config['temperature']}.","",f"Scored {len(scores)} of 10. Mean {doc['mean']}. Sample standard deviation {doc['sample_sd']}.",
             "","|Repeat|Status|Official reward|Steps|Termination|","|---|---|---:|---:|---|"]
    lines += ["|"+"|".join(str(r.get(k,"—")) for k in ("run","status","score","steps","termination"))+"|" for r in rows]
    lines += ["","|Sequence|Distinct sequences|First differing position (1-based)|","|---|---:|---:|"]
    lines += [f"|{k}|{v}|{divergence.get(k) or '—'}|" for k,v in unique.items()]
    (root/"REPORT.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--task", type=int, default=26)
    parser.add_argument("--temperature", type=float, help="Defaults to the cohort actor temperature.")
    args = parser.parse_args()
    if args.temperature is not None and not 0 <= args.temperature <= 2:
        parser.error("Temperature must be between 0 and 2")
    os.umask(0o077)
    run(args.root.resolve(), args.task, args.temperature)
