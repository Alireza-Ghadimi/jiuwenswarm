"""Maintain WebArena benchmark status and progress reports on local disk."""
import argparse
import fcntl
import json
import math
import os
import re
import shutil
import subprocess
import time
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from statistics import fmean

from ..webarena_shopping_rsi.artifacts import identity, read, write
from .completion import is_complete, polling_digest
from .protocol import schedule_limits


CONDITIONS = {
    "source_no_lessons": "Source",
    "no_lessons": "No lesson",
    "text_lessons": "Text lessons",
    "tensor_lessons": "Lesson tensor",
    "experience_tensor": "Experience tensor",
}
SCORES = ("hard", "soft", "fuzzy")
FIELDS = (*SCORES, "rounds", "generated_tokens", "seconds")
PAIRS = (("no_lessons", "source_no_lessons"), ("text_lessons", "no_lessons"),
         ("tensor_lessons", "no_lessons"), ("experience_tensor", "no_lessons"),
         ("tensor_lessons", "text_lessons"), ("experience_tensor", "tensor_lessons"))
INTERVAL = 7200


def optional(path: Path) -> dict:
    try:
        return read(path)
    except FileNotFoundError:
        return {}


def atomic_text(path: Path, body: str) -> None:
    temp = path.with_suffix(".tmp")
    temp.write_text(body, encoding="utf-8")
    temp.replace(path)


def utc(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def estimates(seconds: float) -> str:
    if seconds < 3600:
        return f"about {math.ceil(seconds / 60)} min"
    if seconds < 86400:
        return f"about {seconds / 3600:.1f} h"
    return f"about {seconds / 86400:.1f} days"


def aggregate(values: list) -> dict:
    return {"n": len(values), "mean": fmean(values) if values else None}


def score_tables(chains: list[dict]) -> dict:
    arms = {}
    for role in CONDITIONS:
        rows = [chain[role] for chain in chains if role in chain]
        arms[role] = {key: aggregate([row[key] for row in rows if row.get(key) is not None]) for key in FIELDS}
    pairs = {}
    for a, b in PAIRS:
        rows = [(chain[a], chain[b]) for chain in chains if a in chain and b in chain]
        pairs[f"{a} - {b}"] = {key: aggregate([x[key] - y[key] for x, y in rows
                                                if x.get(key) is not None and y.get(key) is not None])
                                for key in SCORES}
    return {"arms": arms, "pairs": pairs}


@lru_cache(maxsize=4096)
def read_judge_models(path: Path, inode: int, size: int, modified_ns: int) -> str:
    models = set()
    try:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                if not isinstance(row, dict):
                    return "Unverified log"
                if row.get("model"):
                    models.add(str(row["model"]))
                elif row.get("provider") is None and ("session" in row or "rid" in row):
                    models.add("MemT")
                else:
                    models.add("Unknown")
    except (FileNotFoundError, ValueError):
        return "Unverified log"
    if len(models) > 1:
        return "Mixed (" + ", ".join(sorted(models)) + ")"
    return next(iter(models), "No judge request")


def judge_model(folder: Path) -> str:
    path = folder / "judge/requests.jsonl"
    try:
        stat = path.stat()
    except FileNotFoundError:
        return "No judge request"
    return read_judge_models(path, stat.st_ino, stat.st_size, stat.st_mtime_ns)


def chain_incident(task: int, reason, scored: int | None) -> str:
    if isinstance(reason, dict) and set(reason) == {"source_no_lessons"} and scored == 0:
        error = str(reason["source_no_lessons"]).casefold()
        if "timeout" in error and any(label in error for label in ('name="sign in"', "customer/account/login")):
            return identity([task, "source storefront login timeout"])
    return identity([task, str(reason)])


def source_start(source: Path) -> float | None:
    if not (source / "complete.json").is_file():
        try:
            if (source / "requests.jsonl").stat().st_size == 0:
                return None
        except FileNotFoundError:
            return None
    try:
        started = optional(source / "started.json").get("time")
        return datetime.fromisoformat(started).timestamp() if started else None
    except (ValueError, TypeError, AttributeError):
        return None


def snapshot(root: Path) -> dict:
    manifest = optional(root / "manifest.json")
    amendment = optional(root / "schedule-amendment.json")
    policy = optional(root / "retry-policy.json")
    if "judge_model" in manifest:
        policy = dict(policy, judge_model=manifest["judge_model"])
    task_ids = manifest.get("tasks", [])
    repeats, concurrency = schedule_limits(root, manifest)
    tasks = len(task_ids) or 187
    expected = tasks * repeats
    all_scores = []
    cohorts = {}
    judge_counts = {}
    judge_chains = {}
    history = {}
    retries = {}
    invalid_metrics = []
    failed_stages = Counter()
    past_judges = Counter()
    for failure in (root / "interrupted").glob("task-*/chain-*/*/*/failure.json"):
        task_dir, _, stage = failure.relative_to(root / "interrupted").parts[:3]
        failed_stages[task_dir.removeprefix("task-")] += 1
        if stage == "judge":
            path = failure.parent / "requests.jsonl"
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            past_judges[read_judge_models(path, stat.st_ino, stat.st_size, stat.st_mtime_ns)] += 1
    counts = Counter()
    episodes = Counter()
    blocked = {}
    incomplete = []
    task_counts = {}
    task_scores = {}
    blocked_signatures = {}
    blocked_aliases = {}
    chain_starts = []
    for task in task_ids:
        task_folder = root / f"task-{task}"
        if not task_folder.is_dir():
            task_scores[str(task)] = score_tables([])
            continue
        validated_scores = []
        local = Counter()
        retry = optional(task_folder / "retry-state.json")
        if retry:
            retries[str(task)] = retry
        for index in range(1, repeats + 1):
            folder = task_folder / f"chain-{index:02}"
            if not folder.is_dir():
                continue
            try:
                chain = optional(folder / "chain.json")
                status = chain.get("status", "in_progress")
            except (ValueError, AttributeError):
                status = "unverified"
                incomplete.append(str(folder.relative_to(root)))
            if status == "complete" and not is_complete(folder, list(CONDITIONS), file_digest=polling_digest):
                status = "unverified"
                incomplete.append(str(folder.relative_to(root)))
            for receipt in sorted((folder / "blocker-history").glob("*/chain.json")):
                try:
                    past = optional(receipt)
                    if not isinstance(past, dict):
                        raise ValueError("Invalid archived marker")
                except ValueError:
                    history.setdefault(str(task), []).append({
                        "chain": index, "at": receipt.parent.name, "reason": "Unreadable archived chain marker",
                        "receipt": str(receipt.relative_to(root)),
                    })
                    continue
                if past.get("status") == "blocked":
                    history.setdefault(str(task), []).append({
                        "chain": index, "at": past.get("at", receipt.parent.name), "reason": past.get("reason"),
                        "receipt": str(receipt.relative_to(root)),
                    })
            judge = judge_model(folder)
            judge_counts.setdefault(judge, Counter())[status] += 1
            judge_chains[str(folder.relative_to(root))] = {"status": status, "model": judge}
            if status not in ("complete", "blocked"):
                counts["open_chains"] += 1
            if status in ("complete", "blocked"):
                counts[status] += 1
                local[status] += 1
            if status == "blocked":
                reason = chain.get("reason") or "See chain receipt"
                incident = chain_incident(task, reason, chain.get("scored_episodes"))
                blocked_signatures[incident] = str(task)
                blocked_aliases[identity([task, str(reason)])] = incident
                attempts = describe(chain["attempts"]) if chain.get("attempts") else "details in chain receipt"
                blocked.setdefault(str(task), []).append(f"chain {index} · {reason} ({attempts})")
            started = source_start(folder / "source_no_lessons")
            if started is not None:
                chain_starts.append(started)
            scores = {}
            for role in CONDITIONS:
                path = folder / role / "metrics.json"
                if not path.is_file():
                    if (folder / role / "complete.json").is_file():
                        counts["actor_episodes"] += 1
                    continue
                try:
                    metrics = read(path)
                    if not isinstance(metrics, dict):
                        raise ValueError(f"Expected episode metrics at {path}")
                except FileNotFoundError:
                    continue
                except ValueError:
                    invalid_metrics.append(str(path.relative_to(root)))
                    if (folder / role / "complete.json").is_file():
                        counts["actor_episodes"] += 1
                    continue
                counts["actor_episodes"] += 1
                scores[role] = metrics
                episodes[role] += 1
                for field in FIELDS:
                    value = metrics.get(field)
                    if value is not None:
                        if not isinstance(value, (int, float)) or not math.isfinite(value):
                            invalid_metrics.append(f"{path.relative_to(root)} · {field}")
                            metrics[field] = None
            all_scores.append(scores)
            if status == "complete":
                validated_scores.append(scores)
                cohorts.setdefault(judge, []).append(scores)
        if local["complete"] + local["blocked"] == repeats:
            counts["tasks_blocked" if local["blocked"] else "tasks_complete"] += 1
        task_counts[str(task)] = dict(local)
        task_scores[str(task)] = score_tables(validated_scores)
    return {"tasks": tasks, "repeats": repeats, "expected": expected, "concurrency": concurrency, "amendment": amendment, "planned_start": manifest.get("start"),
            "continuous_retry": True, "retry_policy": policy, "retry_states": retries, "history": history,
            "archived_stage_failures": dict(failed_stages), "archived_judge_attempts": dict(past_judges),
            "judge_chain_counts": {judge: dict(count) for judge, count in judge_counts.items()},
            "judge_chains": judge_chains,
            "judge_cohorts": {judge: score_tables(chains) for judge, chains in cohorts.items()},
            "pooled_scope": "All observed episode metrics including active and blocked chains, across judges",
            "invalid_metrics": invalid_metrics,
            "free_gib": shutil.disk_usage(root).free / 1024 ** 3,
            "provisioned": sum(1 for _ in (root / "guests").glob("*/baseline.json")),
            "earliest_chain": min(chain_starts, default=None), "blocked_signatures": blocked_signatures,
            "blocked_aliases": blocked_aliases, "counts": dict(counts), "episodes": dict(episodes),
            "task_scores": task_scores, "task_counts": task_counts, "blocked": blocked, "incomplete": incomplete,
            **score_tables(all_scores),
            "progress": optional(root / "progress.json"), "capacity": optional(root / "capacity.json"),
            "blocker": optional(root / "blocker.json"), "recovery": optional(root / "recovery.json"),
            "finished": (root / "finished.json").is_file()}


def terminal(summary: dict) -> int:
    return summary["counts"].get("complete", 0)


def verified_final(summary: dict) -> bool:
    return summary["finished"] and terminal(summary) == summary["expected"] and not summary["incomplete"]


def number(cell: dict, digits: int) -> str:
    return f"{cell['mean']:.{digits}f} ({cell['n']})" if cell["n"] else "— (0)"


def describe(value) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key}={describe(item)}" for key, item in value.items())
    if isinstance(value, list):
        return ", ".join(map(describe, value))
    return str(value)


def score_rows(tables: dict) -> list[str]:
    lines = ["| Condition | Hard | GPT partial | GPT fuzzy | Rounds | Generated tokens | Wall time (s) |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for role, label in CONDITIONS.items():
        cells = [number(tables["arms"][role][f], 3 if f in SCORES else 1) for f in FIELDS]
        lines.append("| " + " | ".join([label, *cells]) + " |")
    lines.extend(["", "Paired mean differences compare two episodes from the same source chain.", "",
                  "| Difference | Hard | GPT partial | GPT fuzzy |", "|---|---:|---:|---:|"])
    for a, b in PAIRS:
        cells = [number(tables["pairs"][f"{a} - {b}"][f], 3) for f in SCORES]
        lines.append("| " + " | ".join([f"{CONDITIONS[a]} minus {CONDITIONS[b]}", *cells]) + " |")
    return lines


def task_report(summary: dict) -> str:
    lines = ["# WebArena Shopping scores by task", "",
             "Means use validated chains only. Each parenthesized count is the number of available "
             "observations or matched pairs. Unavailable scores have a denominator of zero."]
    for task, tables in summary["task_scores"].items():
        count = summary["task_counts"].get(task, {}).get("complete", 0)
        lines.extend(["", f"## Task {task} ({count}/{summary['repeats']} validated chains)", ""])
        if count:
            lines.extend(score_rows(tables))
        else:
            lines.append("Awaiting a validated chain.")
    return "\n".join(lines) + "\n"


def retry_rows(summary: dict, timestamp: float) -> list[str]:
    policy = summary["retry_policy"]
    lines = ["Each task stays open until all required chains pass completion validation.",
             "Each cohort uses the pre-extraction judge recorded in its request logs. GPT partial and fuzzy describe the two episode scorers.",
             "", "| Pre-extraction judge | Validated chains | Currently blocked | Open or unverified |",
             "|---|---:|---:|---:|"]
    for judge, counts in sorted(summary["judge_chain_counts"].items()):
        other = sum(v for k, v in counts.items() if k not in {"blocked", "complete"})
        lines.append(f"| {judge} | {counts.get('complete', 0)} | {counts.get('blocked', 0)} | {other} |")
    if policy.get("judge_model"):
        lines.extend(["", f"Judge configured for new judge calls · {policy['judge_model']}"])
    if summary["archived_judge_attempts"]:
        lines.extend(["", f"Archived failed judge attempts by observed model · {describe(summary['archived_judge_attempts'])}."])
    for judge, tables in sorted(summary["judge_cohorts"].items()):
        lines.extend(["", f"**Validated chains with pre-extraction judge {judge}**", "", *score_rows(tables)])
    if not summary["judge_cohorts"]:
        lines.extend(["", "Score comparisons will appear with the first validated chain."])
    history = summary["history"]
    retries = summary["retry_states"]
    tasks = sorted(set(history) | set(retries), key=int)
    if tasks:
        lines.extend(["", "Retry history and backoff by task", "",
                      "| Task | Validated | Archived incidents | Waves | Last wave | Next retry (UTC) |",
                      "|---:|---:|---:|---:|---|---|"])
        for task in tasks:
            state = retries.get(task, {})
            validated = summary["task_counts"][task].get("complete", 0)
            retry_at = state.get("next_retry_at")
            schedule = "Complete" if validated == summary["repeats"] else "Awaiting scheduler"
            if retry_at is not None:
                schedule = utc(retry_at) if retry_at > timestamp else f"Ready since {utc(retry_at)}"
            lines.append(f"| {task} | {validated} | {len(history.get(task, []))} | {state.get('attempts', 0)} "
                         f"| {state.get('last_attempt_at') or '—'} | {schedule} |")
    if summary["progress"].get("next_retry_at") is not None:
        lines.extend(["", f"Controller next retry · {utc(summary['progress']['next_retry_at'])}"])
    if history:
        lines.extend(["", "Historical incident reasons and their immutable receipt paths are in watcher-summary.json."])
    if summary["invalid_metrics"]:
        lines.extend(["", f"Invalid episode metrics awaiting repair · {len(summary['invalid_metrics'])}. "
                      "See watcher-summary.json for the affected files."])
    return lines


def render(root: Path, summary: dict, run_start: float | None, timestamp: float) -> str:
    counts = summary["counts"]
    complete, expected = terminal(summary), summary["expected"]
    pct = 100 * complete / expected
    episodes = sum(summary["episodes"].values())
    progress = summary["progress"]
    phase = "Finished" if verified_final(summary) else progress.get("phase", "Implementation and capacity setup")
    if not verified_final(summary) and phase.lower() == "finished":
        phase = "Awaiting completion verification"
    finished_chains = counts.get("complete", 0)
    if summary.get("amendment"):
        change = summary["amendment"]
        run_start = change["effective_at"]
        finished_chains = max(0, complete - change["already_complete"])
    paused = summary.get("outage") or summary["blocker"].get("continuing") is False
    if complete == expected:
        eta = "0 min" if verified_final(summary) else "Awaiting final verification"
    elif not finished_chains:
        eta = "Awaiting a completion under the revised schedule" if summary.get("amendment") else "Awaiting a completed full chain"
        if paused:
            eta += " · Pending blocker resolution"
    elif paused:
        eta = "Pending blocker resolution"
    elif run_start is not None:
        eta = estimates(max(0, timestamp - run_start) / finished_chains * (expected - complete))
    else:
        eta = "Awaiting measured chain throughput"
    detail = " ".join(f"{key}={describe(progress[key])}" for key in ("task", "tasks", "chain", "detail") if key in progress)
    task_blocks = f"| Tasks currently blocked | {len(summary['blocked'])} |"
    lines = ["# WebArena Shopping full benchmark", "", f"{utc(timestamp)} · {phase} {detail}".rstrip(), "",
             "Each independent chain collects one source and four sequential retries. Scores measure task completion.", "",
             "| Measure | Count |", "|---|---:|",
             f"| Tasks with all {summary['repeats']} chains complete | {counts.get('tasks_complete', 0)}/{summary['tasks']} |",
             task_blocks,
             f"| Validated complete chains | {complete}/{expected} ({pct:.1f}%) |",
             f"| Complete chains | {counts.get('complete', 0)} |", f"| Blocked chains | {counts.get('blocked', 0)} |",
             f"| Chains in progress | {counts.get('open_chains', 0)} |",
             f"| Actor episodes complete | {counts.get('actor_episodes', 0)}/{expected * len(CONDITIONS)} |",
             f"| Episodes with metrics | {episodes}/{expected * len(CONDITIONS)} |",
             f"| Storefront replicas provisioned | {summary['provisioned']} |",
             f"| Maximum concurrent chains | {summary['concurrency']} |",
             f"| Estimated time remaining | {eta} |",
             f"| Free storage on the run volume | {summary['free_gib']:.0f} GiB |"]
    lines.append(f"| Archived blocker incidents | {sum(map(len, summary['history'].values()))} |")
    lines.append(f"| Archived failed stage attempts | {sum(summary['archived_stage_failures'].values())} |")
    lines.extend(["", "Means use available observations. Parentheses give the denominator for each metric.", ""])
    lines.extend(retry_rows(summary, timestamp))
    lines.extend(["", "[Per-task averages and paired differences](TASK-SCORES.md)"])
    lines.extend(["", "Missing score counts below are among episodes with metrics. The last column includes pending and blocked episodes.",
                  "", "| Condition | Missing hard | Missing partial | Missing fuzzy | No episode metrics yet |",
                  "|---|---:|---:|---:|---:|"])
    for role, label in CONDITIONS.items():
        n = summary["episodes"].get(role, 0)
        missing = [str(n - summary["arms"][role][f]["n"]) for f in SCORES]
        lines.append("| " + " | ".join([label, *missing, str(expected - n)]) + " |")
    if summary.get("runner"):
        runner = summary["runner"]
        lines.extend(["", f"Benchmark service {runner.get('ActiveState', 'unknown')} "
                      f"({runner.get('SubState', 'unknown')}), automatic restarts {runner.get('NRestarts', 'unknown')}."])
    if summary["capacity"]:
        cap = summary["capacity"]
        info = {k: v for k, v in cap.items() if k in {"status", "passed", "width", "reason", "detail", "evidence"}}
        lines.extend(["", "Capacity test", "", describe(info)[:1400] or f"See {root}/capacity.json"])
    blocker = summary["blocker"]
    outage = summary.get("outage")
    recovery = summary["recovery"]
    if recovery:
        lines.extend(["", f"Latest recovery · {recovery.get('at', '')}", "",
                      str(recovery.get("reason", "See recovery.json")),
                      f"Recovery record · {describe(recovery.get('attempts', 'See recovery.json'))}.",
                      f"Other work continuing when recorded · {describe(recovery.get('continuing'))}."])
    if blocker:
        heading = "Last recorded controller blocker"
        lines.extend(["", heading, "", str(blocker.get("reason", "See blocker.json")),
                      f"Recovery record · {describe(blocker.get('attempts', 'See blocker.json'))}.",
                      f"Other work continuing when recorded · {describe(blocker.get('continuing', 'See blocker.json'))}."])
    if outage:
        lines.extend(["", "Controller outage", "", outage["reason"],
                      f"Recovery record · {describe(outage['attempts'])}.", "Other work continuing · No."])
    if summary["blocked"]:
        lines.extend(["", "Blocked chains by task", ""])
        continuation = "No" if outage or blocker.get("continuing") is False or verified_final(summary) else "See phase and latest task above"
        lines.extend([f"Other work continuing · {continuation}.", ""])
        for task, reasons in summary["blocked"].items():
            lines.append(f"- Task {task} · " + " / ".join(reasons))
    if summary["incomplete"]:
        lines.extend(["", "Chain receipts awaiting completion validation", "", ", ".join(summary["incomplete"])])
    if summary["finished"] and not verified_final(summary):
        lines.extend(["", "The worker wrote a completion marker. The watcher is waiting for terminal receipts and metrics to reconcile."])
    name = "WATCHER-FINAL.md" if verified_final(summary) else "STATUS.md"
    lines.extend(["", f"GB10 report · {root / name}", f"Counts and paired scores · {root / 'watcher-summary.json'}"])
    return "\n".join(lines) + "\n"


def next_update(state: dict, summary: dict, timestamp: float):
    """Coalesce events observed in the same poll. The final report includes the 100% milestone."""
    reasons, tokens = [], []
    state_after = {}
    done = terminal(summary)
    percent = int(done * 10 // summary["expected"]) * 10
    milestone = "validated_milestone"
    if verified_final(summary):
        return "validated-final", "Full run complete", {"validated_final_recorded": True, milestone: 100}
    capacity = summary["capacity"]
    if capacity:
        key = identity({k: capacity.get(k) for k in ("status", "passed", "width", "reason")})
        if state.get("capacity_key") != key:
            reasons.append("Capacity test")
            tokens.append("capacity-" + key[:12])
            state_after["capacity_key"] = key
    blocker = summary["blocker"]
    if blocker and not (blocker.get("continuing") is True and
                        re.fullmatch(r"\d+ chain\(s\) blocked on task \d+", str(blocker.get("reason")))):
        key = identity([blocker.get("id"), blocker.get("reason"), blocker.get("continuing")])
        if key != state.get("blocker_key"):
            reasons.append("Blocker")
            tokens.append("blocker-" + key[:12])
            state_after["blocker_key"] = key
    outage = summary.get("outage")
    if outage and outage["since"] != state.get("reported_outage"):
        reasons.append("Controller outage")
        tokens.append("outage-" + identity(outage["since"])[:12])
        state_after["reported_outage"] = outage["since"]
    recovery_at = summary["recovery"].get("at")
    if recovery_at and recovery_at != state.get("reported_recovery"):
        reasons.append("Recovery")
        tokens.append("recovery-" + identity(recovery_at)[:12])
        state_after["reported_recovery"] = recovery_at
    novel = sorted(set(summary["blocked_signatures"]) - set(state.get("reported_blocks", [])))
    if novel:
        task_ids = sorted({summary["blocked_signatures"][fingerprint] for fingerprint in novel}, key=int)
        reasons.append("Blocked task " + ", ".join(task_ids))
        tokens.append("tasks-" + identity(novel)[:12])
        state_after["reported_blocks"] = sorted(set(state.get("reported_blocks", [])) | set(novel))
    verification = "unvalidated_final"
    if summary["finished"] and not verified_final(summary) and not state.get(verification):
        reasons.append("Final verification pending")
        tokens.append("validated-verify")
        state_after[verification] = True
    if percent > state.get(milestone, 0) and percent < 100:
        reasons.append(f"{percent}% of chains complete")
        tokens.append(f"validated-p{percent:02}")
        state_after[milestone] = percent
    last_update = state.get("last_local_update", state.get("last_sent", state["started"]))
    if not tokens and timestamp - last_update >= INTERVAL:
        reasons.append("Two-hour progress")
        tokens.append(f"t{int(last_update)}")
    if not tokens:
        return None
    return "_".join(tokens), " · ".join(reasons), state_after


def runner_status() -> dict:
    result = subprocess.run(["systemctl", "--user", "show", "webarena-full.service",
                             "--property=ActiveState,SubState,Result,NRestarts,LoadState"],
                            check=False, capture_output=True, text=True, timeout=15)
    return dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)


def check_runner(state: dict, summary: dict, runner: dict, timestamp: float) -> None:
    summary["runner"] = runner
    if runner.get("ActiveState") == "active":
        state["runner_seen_active"] = True
        state.pop("down_since", None)
        return
    finished = verified_final(summary)
    if (finished or summary["blocker"].get("continuing") is False or not state.get("runner_seen_active")
            or runner.get("ActiveState") not in {"inactive", "failed", "activating", "deactivating"}):
        return
    since = state.setdefault("down_since", timestamp)
    if timestamp - since >= 180:
        summary["outage"] = {
            "since": since,
            "reason": "The WebArena benchmark service has not returned to active state for three minutes.",
            "attempts": [f"Checked systemd across watcher polls since {utc(since)}",
                         f"Service result {runner.get('Result')}, automatic restarts {runner.get('NRestarts')}"],
            "continuing": False,
        }


def tick(root: Path, timestamp: float, runner: dict | None = None) -> bool:
    state_path = root / "watcher-state.json"
    state = optional(state_path)
    summary = snapshot(root)
    final_key = "validated_final_recorded"
    if state.get("delivery") != "local-only":
        for old in (root / "outbox").glob("*.json"):
            if not (root / "mail" / old.name).is_file():
                archive = old.parent / "disabled"
                archive.mkdir(exist_ok=True)
                old.rename(archive / old.name)
        if "pending" in state:
            state["disabled_pending"] = state.pop("pending")
        state["delivery"] = "local-only"
    if not verified_final(summary):
        state.pop(final_key, None)
        if (root/"WATCHER-FINAL.md").exists():
            archived = root/"interrupted"/"final-reports"/str(time.time_ns())
            archived.mkdir(parents=True)
            (root/"WATCHER-FINAL.md").rename(archived/"WATCHER-FINAL.md")
            prior_final = root/"updates/validated-final.md"
            if prior_final.is_file():
                prior_final.rename(archived/prior_final.name)
    if runner is not None:
        check_runner(state, summary, runner, timestamp)
    if "started" not in state:
        start = summary["planned_start"]
        state["started"] = datetime.fromisoformat(start).timestamp() if start else timestamp
    if summary["earliest_chain"] is not None:
        state["run_started"] = min(timestamp, summary["earliest_chain"])
    else:
        state.pop("run_started", None)
    prior = set(state.get("reported_blocks", []))
    if prior:
        state["reported_blocks"] = sorted(prior | {summary["blocked_aliases"].get(key, key) for key in prior})
    body = render(root, summary, state.get("run_started"), timestamp)
    atomic_text(root / "TASK-SCORES.md", task_report(summary))
    atomic_text(root / "STATUS.md", body)
    write(root / "watcher-summary.json", summary)
    if verified_final(summary):
        atomic_text(root / "WATCHER-FINAL.md", body)
    event = next_update(state, summary, timestamp)
    if event:
        key, title, changes = event
        log = root / "updates"
        log.mkdir(exist_ok=True)
        path = log / f"{key}.md"
        if not path.exists():
            update_body = body.replace("](TASK-SCORES.md)", "](../TASK-SCORES.md)")
            atomic_text(path, f"{title}\n\n{update_body}")
        state.update(changes)
        state["last_local_update"] = timestamp
    write(state_path, state)
    return bool(state.get(final_key)) and verified_final(summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    root = args.root.resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (root / "watcher.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while True:
            if tick(root, time.time(), runner_status()) or args.once:
                return
            time.sleep(60)


if __name__ == "__main__":
    main()
