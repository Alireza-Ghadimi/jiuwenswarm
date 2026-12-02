"""Freeze one proxy judgment and one full-field bundle from observable evidence."""
import json
import re
from pathlib import Path

from .artifacts import append, canonical, read, records, write


def judgment(value: dict) -> dict:
    if (not isinstance(value, dict) or set(value) != {"status", "explanation"}
            or value["status"] not in ("success", "failure") or not isinstance(value["explanation"], str)
            or not value["explanation"].strip()):
        raise ValueError("Expected a success/failure status and explanation")
    return value


def structured(model, folder: Path, system: str, prompt: str, role: str, seed: int, decoder=json.loads) -> object:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    write(folder / "input.json", messages)
    out, temperature = (1024, 0.0) if role == "judge" else (2048, 1.0)
    with model.reader(folder, False) as session:
        for attempt in range(2):
            raw = model.query(session, messages, out, temperature, seed, folder / "requests.jsonl")
            (folder / f"raw-{attempt}.txt").write_text(raw, encoding="utf-8")
            try:
                data = decoder(raw)
                if role == "judge":
                    judgment(data)
                else:
                    canonical(data)
            except (ValueError, TypeError) as exc:
                append(folder / "parser.jsonl", {"attempt": attempt, "error": str(exc)})
                if attempt == 1:
                    raise ValueError(f"Invalid {role} after one formatting repair") from exc
                messages.extend([{"role": "assistant", "content": raw}, {"role": "user",
                                 "content": "Return only valid JSON in the requested schema. Keep your assessment."}])
                continue
            append(folder / "parser.jsonl", {"attempt": attempt, "valid": True})
            write(folder / "parsed.json", data)
            return data


def bounded_evidence(model, source: Path, intent: str) -> dict:
    from .harness import final_response
    trace = records(source / "trajectory.jsonl")
    endpoint = trace[-1] if "observation" in trace[-1] else next(r for r in reversed(trace) if "observation" in r)
    tokenizer = model.fmt.tokenizer
    # Shared deterministic projection. Preserve every action/error, final answer, and both ends of each AX tree.
    for cap in (8192, 4096, 2048, 1024, 512, 256):
        history = []
        dropped = []
        for row in trace:
            if "observation" not in row:
                history.append(row)
                continue
            obs = row["observation"]
            tree = obs["axtree_txt"]
            ids = tokenizer.encode(tree, add_special_tokens=False)
            allowance = cap * (2 if row is endpoint else 1)
            if len(ids) > allowance:
                half = allowance // 2
                tree = tokenizer.decode(ids[:half]) + "\n[... omitted ...]\n" + tokenizer.decode(ids[-half:])
            dropped.append(max(0, len(ids)-allowance))
            history.append({"url": obs["url"], "tree": tree, "last_action_error": obs["last_action_error"]})
        data = {"intent": intent, "history": history, "final_response": final_response(endpoint["observation"]),
                "observation_token_cap": cap, "omitted_tokens_per_observation": dropped}
        if len(tokenizer.encode(json.dumps(data, ensure_ascii=False))) <= model.limit(2048)-4096:
            return data
    raise ValueError("Observable evidence exceeds budget")


def judge(model, folder: Path, source: Path, task: dict, seed: int, *, evidence_model=None) -> None:
    from autoeval.prompts import build_text_eval_prompt
    data = bounded_evidence(model if evidence_model is None else evidence_model, source, task["intent"])
    write(folder / "observable.json", data)
    history = list(data["history"])
    last = max(i for i, row in enumerate(history) if "tree" in row)
    final = history.pop(last)
    prompt, system = build_text_eval_prompt(json.dumps(final, ensure_ascii=False), task["intent"],
                                            data["final_response"], json.dumps(history, ensure_ascii=False))
    system = system.partition("*IMPORTANT*")[0] + (
        'Respond in English. Return only a JSON object with "status" ("success" or "failure") '
        'and a brief observation-grounded "explanation".')
    structured(model, folder, system, prompt, "judge", seed)


def extract(model, folder: Path, judged: Path, task: dict, seed: int, decoder=json.loads) -> None:
    from prompts.memory_instruction import FAILED_SI, SUCCESSFUL_SI
    pred = judgment(read(judged / "parsed.json"))
    instructions = SUCCESSFUL_SI if pred["status"] == "success" else FAILED_SI
    system = instructions.partition("## Output Format")[0] + (
        '\nWrite in English. Return only a JSON array of 1 to 3 objects with exactly the string '
        'fields "title", "description", and "content".')
    inputs = {"observable_trajectory": read(judged / "observable.json"), "proxy_judgment": pred}
    items = structured(model, folder, system, json.dumps(inputs, ensure_ascii=False), "extractor", seed, decoder)
    freeze_items(folder, task, items)


def freeze_items(folder: Path, task: dict, items: list) -> None:
    payload = canonical(items)
    (folder / "lessons.txt").write_bytes(payload.encode("utf-8"))
    words = set(re.findall(r"\b[\w-]{5,}\b", task["intent"].casefold()))
    write(folder / "lessons.json", {"serialization": "ordered-full-fields-utf8-lf-v1", "items": items,
                                    "incidental_literal_overlap": sorted(words & set(re.findall(
                                        r"\b[\w-]{5,}\b", payload.casefold())))})
