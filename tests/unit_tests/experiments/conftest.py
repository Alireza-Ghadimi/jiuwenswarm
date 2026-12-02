import json

import pytest

from scripts.experiments.webarena_full_chains.protocol import ROLES
from scripts.experiments.webarena_shopping_rsi.artifacts import digest, identity, stage, write


@pytest.fixture
def accepted_chain():
    """Write independent stage files and seal them through the production stage writer."""
    def make(folder, score=0, judge=None, *, overrides=None):
        model = "gpt-6.2-sol"
        judge = judge or {"model": model}
        for name in (*ROLES, "judge", "extractor", "encoding", "raw_experience"):
            metrics = {"hard": score, "soft": score, "fuzzy": score, "rounds": 2, "generated_tokens": 6, "seconds": 10}
            metrics.update((overrides or {}).get(name, {}))
            metrics["hard_status"] = "unavailable" if metrics["hard"] is None else "evaluated"
            def save(out):
                if name in ROLES:
                    for filename in ("closed.json", "actor.json", "reset_receipt.json", "first_input.json", "route.json",
                                     "browser_start.json", "result.json", "memory_audit.json", "official_trace.jsonl"):
                        write(out/filename, {})
                    (out/"trajectory.jsonl").write_text('{"observation":"fixture"}\n')
                    (out/"requests.jsonl").write_text('{"output_tokens":6}\n')
                    write(out/"official_evaluation.json", {"reward": metrics["hard"], "status": metrics["hard_status"]})
                elif name == "judge":
                    write(out/"observable.json", {})
                    write(out/"parsed.json", {"status": "failure", "explanation": "fixture"})
                    (out/"requests.jsonl").write_text(json.dumps(judge)+"\n")
                elif name == "extractor":
                    write(out/"lessons.json", {"items": []})
                    (out/"lessons.txt").write_text("lesson fixture")
                else:
                    archive = "lesson.safetensors" if name == "encoding" else "experience.safetensors"
                    (out/archive).write_bytes(b"saved tensor")
                    document = (folder/"extractor/lessons.txt" if name == "encoding"
                                else folder/"source_no_lessons/trajectory.jsonl")
                    write(out/"encoding_receipt.json", {"restored": True, "sha256": digest(out/archive),
                                                        "native": {"path": "fixture.safetensors"},
                                                        "payload_sha256": digest(document)})
            path = folder/name
            stage(path, {"stage": name}, False, save)
            if name in ROLES:
                write(path/"metrics.json", metrics)
                for kind in ("soft", "fuzzy"):
                    grade = {"kind": kind, "model": model, "score": metrics[kind], "rubric": kind, "input": {}}
                    write(path/f"gpt-{kind}.json", dict(grade, input_sha256=identity([kind, {}, model])))
        write(folder/"chain.json", {"status": "complete"})
        return folder
    return make
