"""Freeze a verified experiment implementation and release its waiting controller."""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import digest, now, read, write


def freeze(root: Path, repository: Path) -> None:
    manifest = read(root / "manifest.json")
    if (len(set(manifest["tasks"])), manifest["chains_per_task"], manifest["width"]) != (187, 10, 10):
        raise ValueError("Expected the full Shopping protocol")
    ready = root / "launch-ready.json"
    if ready.exists():
        receipt = read(ready)
        if (digest(root / "manifest.json") != receipt["manifest_sha256"] or
                any(digest(root / "software" / name) != sha for name, sha in receipt["files"].items())):
            raise ValueError("Frozen code or manifest changed")
        return
    software = root / "software"
    candidate = root / "software.partial"
    if software.exists() or candidate.exists():
        raise FileExistsError("Retain the partial release and reconcile its contents before retrying")
    target = candidate / "scripts/experiments"
    shutil.copytree(repository / "scripts/experiments", target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    hashes = {str(p.relative_to(candidate)): digest(p) for p in sorted(candidate.rglob("*")) if p.is_file()}
    revision = subprocess.check_output(["git", "-C", repository, "rev-parse", "HEAD"], text=True).strip()
    os.rename(candidate, software)
    write(ready, {"at": now(), "revision": revision, "manifest_sha256": digest(root / "manifest.json"), "files": hashes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    os.umask(0o077)
    freeze(parser.parse_args().root.resolve(), Path(__file__).resolve().parents[3])
