"""The same chain acceptance rule for the controller and local reporting."""
import argparse
from functools import lru_cache
import math
import time
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import SOURCE, digest, identity, read, verify
from .protocol import ACTOR_OUTPUTS, ROLES, same_roles, schedule_limits, validate_manifest
from .scoring import MODEL


@lru_cache(maxsize=8192)
def _large_file_digest(path: Path, dev: int, inode: int, size: int, modified: int, changed: int) -> str:
    return digest(path)


def polling_digest(path: Path) -> str:
    """Reuse large-file hashes only across watcher polls with unchanged filesystem metadata."""
    stat = path.stat()
    if stat.st_size < 1024 * 1024:
        return digest(path)
    return _large_file_digest(path, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


STAGE_OUTPUTS = {
    "raw_experience": {"experience.safetensors", "encoding_receipt.json"},
    "encoding": {"lesson.safetensors", "encoding_receipt.json"},
    "judge": {"observable.json", "parsed.json"},
    "extractor": {"lessons.txt", "lessons.json"},
}


def measurement_hashes(case: Path, roles) -> dict:
    return {f"{role}/{name}": digest(case/role/name) for role in roles
            for name in ("metrics.json", "gpt-soft.json", "gpt-fuzzy.json")}


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def ready_to_complete(case: Path, roles, *, file_digest=digest) -> bool:
    try:
        if not same_roles(roles, ROLES):
            return False
        outputs = {}
        for name in (*roles, *STAGE_OUTPUTS):
            folder = case/name
            started = read(folder/"started.json")
            key = identity(started["inputs"])
            receipt = verify(folder, key, file_digest=file_digest)
            required = STAGE_OUTPUTS.get(name, ACTOR_OUTPUTS) | {"started.json"}
            outputs[name] = receipt["outputs"]
            if started["input_hash"] != key or not required.issubset(receipt["outputs"]):
                return False
        for stage, archive, source, document in (
            ("raw_experience", "experience.safetensors", SOURCE, "trajectory.jsonl"),
            ("encoding", "lesson.safetensors", "extractor", "lessons.txt"),
        ):
            encoding = read(case/stage/"encoding_receipt.json")
            if (encoding["sha256"] != outputs[stage][archive]
                    or encoding["payload_sha256"] != outputs[source][document] or not encoding["restored"]):
                return False
        seal = case/"measurements.json"
        if seal.exists() and read(seal) != measurement_hashes(case, roles):
            return False
        for role in roles:
            folder = case/role
            metrics = read(folder/"metrics.json")
            official = read(folder/"official_evaluation.json")
            hard = metrics["hard"]
            if (metrics["hard_status"], hard) != (official["status"], official["reward"]):
                return False
            if hard is None:
                if official["status"] != "unavailable":
                    return False
            elif official["status"] != "evaluated" or not number(hard) or not 0 <= hard <= 1:
                return False
            if any(type(metrics[key]) is not int or metrics[key] < 0 for key in ("rounds", "generated_tokens")):
                return False
            if not number(metrics["seconds"]) or metrics["seconds"] < 0:
                return False
            for kind in ("soft", "fuzzy"):
                score = metrics[kind]
                grade = read(folder/f"gpt-{kind}.json")
                if (not number(score) or not 0 <= score <= 1 or (kind == "fuzzy" and score not in (0, 1))
                        or grade["model"] != MODEL or grade["kind"] != kind or grade["score"] != score
                        or grade["input_sha256"] != identity([grade["rubric"], grade["input"], MODEL])):
                    return False
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return True


def is_complete(case: Path, roles, *, file_digest=digest) -> bool:
    try:
        marker = read(case/"chain.json")
        if marker.get("status") != "complete" or not ready_to_complete(case, roles, file_digest=file_digest):
            return False
        # Older chain markers predate the separate seal on post-episode measurements.
        return ("measurements_sha256" not in marker
                or digest(case/"measurements.json") == marker["measurements_sha256"])
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def reconcile_finished(root: Path) -> None:
    """Before a service resume, reopen a finished run if its on-disk evidence has changed."""
    marker = root/"finished.json"
    if marker.is_file():
        manifest = read(root/"manifest.json")
        validate_manifest(manifest)
        slots, _ = schedule_limits(root, manifest)
        for tid in manifest["tasks"]:
            for slot in range(1, slots+1):
                if not is_complete(root/f"task-{tid}"/f"chain-{slot:02}", manifest["roles"]):
                    archive = root/"interrupted"/"final"/str(time.time_ns())
                    archive.mkdir(parents=True)
                    marker.rename(archive/"finished.json")
                    return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify an existing final marker before resuming")
    parser.add_argument("root", type=Path)
    reconcile_finished(parser.parse_args().root)
