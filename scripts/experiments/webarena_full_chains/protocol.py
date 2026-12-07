"""The fixed experimental design used at preparation, release and execution."""
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import ARMS, SOURCE, digest, read

RETRIES = (*ARMS, "experience_tensor")
ROLES = (SOURCE, *RETRIES)
ACTOR_OUTPUTS = frozenset({
    "closed.json", "actor.json", "reset_receipt.json", "first_input.json", "route.json", "browser_start.json",
    "result.json", "trajectory.jsonl", "official_trace.jsonl", "official_evaluation.json", "requests.jsonl",
    "memory_audit.json",
})
TASK_COUNT = 187
WIDTH = 10


def same_roles(names, required: tuple[str, ...]) -> bool:
    return (isinstance(names, (list, tuple)) and len(names) == len(required)
            and all(isinstance(name, str) for name in names) and set(names) == set(required))


def validate_manifest(manifest: dict) -> None:
    tasks = manifest.get("tasks")
    if (not isinstance(tasks, list) or len(tasks) != TASK_COUNT or any(type(t) is not int for t in tasks)
            or len(set(tasks)) != TASK_COUNT
            or any(type(manifest.get(k)) is not int or manifest[k] != WIDTH for k in ("width", "chains_per_task"))):
        raise ValueError("Expected 187 distinct Shopping tasks and ten concurrent chains per task")
    if not same_roles(manifest.get("roles"), ROLES) or not same_roles(manifest.get("retries"), RETRIES):
        raise ValueError("Expected the source and all four distinct retry roles")


def shopping_tasks(catalog: Path) -> dict:
    return {task["task_id"]: task for task in read(catalog) if task["sites"] == ["shopping"]}


def schedule_limits(root: Path, manifest: dict) -> tuple[int, int]:
    """A schedule amendment changes slot selection without changing stage identity."""
    amendment = root / "schedule-amendment.json"
    if amendment.exists():
        plan = read(amendment)
        if (plan["chains_per_task"], plan["max_active_chains"]) != (3, 6):
            raise ValueError("Unsupported schedule amendment")
        if plan["manifest_sha256"] != digest(root/"manifest.json"):
            raise ValueError("Schedule amendment belongs to another manifest")
        return 3, 6
    slots = manifest.get("chains_per_task", WIDTH)
    return slots, manifest.get("width", slots)
