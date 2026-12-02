"""The same chain acceptance rule for the controller and local reporting."""
import math
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import read
from .scoring import MODEL


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def ready_to_complete(case: Path, roles) -> bool:
    try:
        for name in (*roles, "raw_experience", "judge", "extractor", "encoding"):
            receipt = read(case/name/"complete.json")
            if not receipt.get("input_hash") or not receipt.get("outputs"):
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
                        or not grade["input_sha256"]):
                    return False
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return True


def is_complete(case: Path, roles) -> bool:
    try:
        marker = read(case/"chain.json")
    except (OSError, ValueError):
        return False
    return marker.get("status") == "complete" and ready_to_complete(case, roles)
