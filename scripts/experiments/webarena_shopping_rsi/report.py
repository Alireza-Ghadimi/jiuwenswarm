"""Rebuild descriptive results offline. Null denotes a missing measurement."""
import csv
from pathlib import Path

from .artifacts import ARMS, SOURCE, read, records, verify, write


def report(root: Path) -> dict:
    tasks = read(root / "tasks.json")["selected"]
    rows = []
    for task in tasks:
        tid = str(task["task_id"])
        judged = root / "lessons" / tid / "judge"
        encoded = root / "snapshots" / tid
        for arm in (SOURCE, *ARMS):
            folder = root / "source" / tid if arm == SOURCE else root / "retries" / tid / arm / "1"
            status = "not_run"
            result = {}
            evaluation = {}
            calls = records(folder / "requests.jsonl") if (folder / "requests.jsonl").exists() else []
            audit = {}
            failure = {}
            if (folder / "complete.json").exists():
                verify(folder)
                result = read(folder / "result.json")
                evaluation = read(folder / "official_evaluation.json")
                audit = read(folder / "memory_audit.json")
                status = evaluation["status"]
            elif folder.exists():
                status = "infrastructure_invalid"
                if (folder / "failure.json").exists():
                    failure = read(folder / "failure.json")
                if (folder / "memory_audit.json").exists():
                    audit = read(folder / "memory_audit.json")
            judge = read(judged / "parsed.json") if (judged / "complete.json").exists() else {}
            encoding = read(encoded / "encoding_receipt.json") if (encoded / "complete.json").exists() else {}
            observed = status in ("evaluated", "unavailable")
            prompt_match = None
            frozen = root / "lessons" / tid / "extractor" / "lessons.txt"
            if frozen.is_file() and calls:
                payload = frozen.read_bytes().decode("utf-8")
                systems = [c["messages"][0]["content"] for c in calls]
                if arm == "text_lessons":
                    prompt_match = all(s.endswith("\n\n" + payload) for s in systems)
                else:
                    prompt_match = all(payload not in s for s in systems)
            row = {"task": int(tid), "template": task["intent_template_id"], "condition": arm, "status": status,
                   "reward": evaluation.get("reward"), "proxy_source_judgment": judge.get("status"),
                   "termination": result.get("termination"), "steps": result.get("steps"),
                   "browser_actions": result.get("browser_actions"), "model_calls": len(calls) if observed or calls else None,
                   "failure": failure.get("message"), "failure_type": failure.get("type"),
                   "system_lesson_placement_verified": prompt_match,
                   "native_transaction_unchanged": audit.get("unchanged_flags"),
                   "published_tensor_unchanged": audit.get("published_tensor_unchanged"),
                   "empty_native_export": audit.get("empty_export"),
                   "parser_errors": result.get("parser_errors"), "repairs": result.get("parser_repairs"),
                   "seconds": result.get("seconds"), "load_seconds": audit.get("initialization_seconds"),
                   "snapshot_bytes": encoding.get("bytes"), "encoding_seconds": encoding.get("seconds")}
            for field in ("input_tokens", "output_tokens", "seconds"):
                measured = [c[field] for c in calls if c.get(field) is not None]
                row["model_" + field] = sum(measured) if len(measured) == len(calls) and (observed or calls) else None
            extract = root / "lessons" / tid / "extractor"
            for phase, directory in (("judge", judged), ("extractor", extract)):
                evidence = records(directory / "requests.jsonl") if (directory / "requests.jsonl").exists() else []
                for field in ("seconds", "input_tokens", "output_tokens"):
                    row[phase + "_" + field] = sum(c[field] for c in evidence if field in c) if evidence else None
            if arm != SOURCE and observed:
                source_path = root / "source" / tid / "trajectory.jsonl"
                def action_errors(path):
                    return {r["observation"]["last_action_error"] for r in records(path)
                            if "observation" in r and r["observation"]["last_action_error"]}
                row["repeated_source_browser_errors"] = len(action_errors(source_path) &
                                                             action_errors(folder / "trajectory.jsonl"))
            rows.append(row)
    pairs = {}
    for first, second in ((ARMS[1], ARMS[0]), (ARMS[2], ARMS[0]), (ARMS[2], ARMS[1])):
        differences = []
        for t in tasks:
            rewards = {r["condition"]: r["reward"] for r in rows if r["task"] == t["task_id"]}
            if rewards[first] is not None and rewards[second] is not None:
                differences.append(rewards[first]-rewards[second])
        n = len(differences)
        pairs[f"{first} - {second}"] = {"n": n, "missing_or_invalid": len(tasks)-n,
            "wins": sum(d > 0 for d in differences), "losses": sum(d < 0 for d in differences),
            "ties": differences.count(0), "mean_delta": sum(differences)/n if n else None}
    summary = {"experiment": "same-task retry adaptation", "rows": rows, "pairs": pairs}
    write(root / "summary.json", summary)
    with (root / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)
    lines = ["# WebArena Shopping same-task retry adaptation", "",
             "|Task|Condition|Official reward|Status|Steps|Model seconds|", "|---|---|---:|---|---:|---:|"]
    def cell(value):
        return "—" if value is None else str(round(value, 3)) if isinstance(value, float) else str(value)
    for r in rows:
        lines.append("|"+"|".join(cell(r[k]) for k in ("task","condition","reward","status","steps","model_seconds"))+"|")
    lines.extend(["", "## Paired official rewards", "",
                  "|Comparison|Complete pairs|Missing or invalid|Wins|Losses|Ties|Mean difference|",
                  "|---|---:|---:|---:|---:|---:|---:|"])
    for key, v in pairs.items():
        lines.append("|" + key + "|" + "|".join(cell(v[k]) for k in ("n","missing_or_invalid","wins","losses","ties","mean_delta")) + "|")
    lines.extend(["", "Each denominator includes tasks with two available official retry rewards. "
                  "The source attempt and proxy judgment are reported separately. "
                  "This engineering sample supports descriptive comparisons only.",
                  "", "See summary.csv for timing, tokens and matching browser-error counts. "
                  "Matching error text is an automated recurrence check. Semantic recurrence needs trajectory review."])
    (root / "REPORT.md").write_text("\n".join(lines)+"\n")
    return summary
