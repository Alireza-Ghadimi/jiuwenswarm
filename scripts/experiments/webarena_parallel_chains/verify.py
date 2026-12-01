"""Verify the raw-source and lesson archives and check the three paired retries."""
import argparse
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import ARMS, SOURCE, canonical, digest, identity, read, records, verify, write
from .__main__ import intervals_overlap


def audit(root: Path) -> list[dict]:
    manifest = read(root / "manifest.json")
    baseline = read(root / "isolation.json")["original_snapshot"]
    rows = []
    sessions = set()
    for task in manifest["tasks"]:
        for repeat in range(1, manifest["chains_per_task"] + 1):
            case = root / f"task-{task}" / f"chain-{repeat:02}"
            for role in (SOURCE, "raw_experience", "judge", "extractor", "encoding", *ARMS):
                verify(case / role)
            raw = read(case / "raw_experience/encoding_receipt.json")
            lesson = read(case / "encoding/encoding_receipt.json")
            payload = (case / "extractor/lessons.txt").read_text(encoding="utf-8")
            if canonical(read(case / "extractor/lessons.json")["items"]) != payload:
                raise ValueError("Lesson fields differ from frozen text")
            for receipt, tensor, document in (
                (raw, "raw_experience/experience.safetensors", f"{SOURCE}/trajectory.jsonl"),
                (lesson, "encoding/lesson.safetensors", "extractor/lessons.txt"),
            ):
                if (digest(case / tensor) != receipt["sha256"] or digest(case / document) != receipt["payload_sha256"]
                        or not receipt["restored"] or not receipt["tensors"]):
                    raise ValueError(f"Unverified archive in {case / tensor}")
            if raw["sha256"] == lesson["sha256"] or raw["native"] == lesson["native"]:
                raise ValueError("Experience and lessons must be separate snapshots")
            ids = [raw["writer"], raw["verifier"], lesson["writer"], lesson["verifier"],
                   read(case / "judge/memory_audit.json")["session"]]
            extraction = records(case / "extractor/requests.jsonl")
            if not extraction or any(call["model"] != manifest["extractor_model"] for call in extraction):
                raise ValueError("Extractor model identity differs")
            first = read(case / SOURCE / "first_input.json")
            base_system = records(case / SOURCE / "requests.jsonl")[0]["messages"][0]["content"]
            scores, lanes, retries = {}, set(), []
            for role in (SOURCE, *ARMS):
                folder = case / role
                reset = read(folder / "reset_receipt.json")
                memory = read(folder / "memory_audit.json")
                calls = records(folder / "requests.jsonl")
                ids.append(memory["session"])
                if (read(folder / "first_input.json") != first
                        or reset["baseline_id"] != baseline or not memory["unchanged_flags"]
                        or read(folder / "route.json") != {"replica": str(17873 + reset["replica"]), "authenticated": True}):
                    raise ValueError(f"Invalid starting state or memory mutation in {folder}")
                if role == "tensor_lessons":
                    if not (memory["master_unchanged"] and memory["published_tensor_unchanged"]
                            and memory["has_memory"] and memory["memory_read"]):
                        raise ValueError("Tensor reader audit failed")
                elif memory["has_memory"] or not memory["empty_export"]:
                    raise ValueError("Unexpected memory in empty actor")
                expected = base_system + "\n\n" + payload if role == "text_lessons" else base_system
                if not calls or any(c["messages"][0]["content"] != expected or c["session"] != memory["session"]
                                    for c in calls):
                    raise ValueError(f"Actor isolation or prompt placement failed in {folder}")
                if role != SOURCE:
                    inputs = read(folder / "started.json")["inputs"]
                    if (inputs["encoding"] != identity(read(case / "encoding/complete.json"))
                            or inputs["lessons"] != identity(read(case / "extractor/complete.json"))):
                        raise ValueError("Retry refers to a different frozen lesson")
                    lanes.add(reset["replica"])
                    retries.append(calls)
                scores[role] = read(folder / "official_evaluation.json")["reward"]
            peak, seconds = intervals_overlap(retries)
            if len(lanes) != 3 or peak != 3 or seconds <= 0:
                raise ValueError("Three concurrent retry sessions were not verified")
            if len(set(ids)) != len(ids) or sessions.intersection(ids):
                raise ValueError("Reused native session")
            sessions.update(ids)
            rows.append({"task": task, "chain": repeat, "scores": scores, "three_inflight_seconds": seconds,
                         "raw_sha256": raw["sha256"], "lesson_sha256": lesson["sha256"]})
    write(root / "verification.json", {"verified_chains": rows})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    for row in audit(parser.parse_args().root):
        print(row["task"], row["chain"], row["scores"])
