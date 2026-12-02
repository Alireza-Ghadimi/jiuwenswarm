"""Freeze a verified experiment implementation and release its waiting controller."""
import argparse
import fcntl
import os
import shutil
import subprocess
import time
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import digest, now, read, write
from .protocol import validate_manifest


def freeze(root: Path, repository: Path) -> None:
    manifest = read(root / "manifest.json")
    validate_manifest(manifest)
    with (root / ".release.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _release(root, repository)


def _release(root: Path, repository: Path) -> None:
    ready = root / "launch-ready.json"
    if ready.exists():
        receipt = read(ready)
        if (digest(root / "manifest.json") != receipt["manifest_sha256"] or
                any(digest(root / "software" / name) != sha for name, sha in receipt["files"].items())):
            raise ValueError("Frozen code or manifest changed")
        return
    software = root / "software"
    candidate = root / "software.partial"
    if candidate.exists():
        archived = root / "interrupted" / "release" / str(time.time_ns())
        archived.mkdir(parents=True)
        candidate.rename(archived / candidate.name)
    target = candidate / "scripts/experiments"
    shutil.copytree(repository / "scripts/experiments", target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    hashes = {str(p.relative_to(candidate)): digest(p) for p in sorted(candidate.rglob("*")) if p.is_file()}
    if software.exists():
        published = {str(p.relative_to(software)): digest(p) for p in software.rglob("*") if p.is_file()}
        if published != hashes:
            raise ValueError("Unreleased software differs from the current checkout")
        shutil.rmtree(candidate)
    else:
        os.rename(candidate, software)
    revision = subprocess.check_output(["git", "-C", repository, "rev-parse", "HEAD"], text=True).strip()
    write(ready, {"at": now(), "revision": revision, "manifest_sha256": digest(root / "manifest.json"), "files": hashes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    os.umask(0o077)
    freeze(parser.parse_args().root.resolve(), Path(__file__).resolve().parents[3])
