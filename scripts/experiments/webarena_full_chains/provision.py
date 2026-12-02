"""Prepare a full run from the verified, offline canonical storefront. No guests or actors are started."""
import argparse
import fcntl
import json
import os
import subprocess
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import PIN, digest, identity, now, read, write
from ..webarena_shopping_rsi.native import Model
from ..webarena_shopping_rsi.reset import BASELINE, IMAGE
from .freeze import freeze
from .protocol import RETRIES, ROLES, WIDTH, shopping_tasks, validate_manifest
from .scoring import MODEL


def verified_baseline(source: Path) -> dict:
    receipt = read(source / "baseline.json")
    monitor = source / "monitor.sock"
    if monitor.exists():
        raise RuntimeError(f"Stop the storefront before cloning its disk: {monitor}")
    snap = receipt["qemu_snapshot"]
    if (receipt["mutation_restored"] is not True or receipt["image"] != IMAGE
            or receipt["snapshot"] != BASELINE or snap["name"] != BASELINE
            or receipt["baseline_id"] != identity([snap, IMAGE])
            or receipt["monitor"] != str(monitor) or receipt["url"] != "http://127.0.0.1:17872"
            or not receipt.get("account_id") or not receipt.get("state_sha256")):
        raise ValueError("Expected a verified canonical Shopping reset receipt")
    tools = source / "toolchain/root/usr"
    env = dict(os.environ, LD_LIBRARY_PATH=str(tools/"lib/aarch64-linux-gnu"))
    info = json.loads(subprocess.check_output([tools/"bin/qemu-img", "info", "--output=json",
                                               source/"shopping.qcow2"], env=env))
    if info["format"] != "qcow2" or not any(all(s.get(k) == v for k, v in snap.items())
                                            for s in info.get("snapshots", [])):
        raise ValueError("Offline disk does not contain the verified Shopping snapshot")
    return receipt


def provision(root: Path, *, checkpoint: Path, state_dir: Path, memt_url: str) -> None:
    root = root.resolve()
    source = root.parent / "deps/storefront"
    rb = root.parent / "deps/reasoning-bank"
    catalog = rb / "third_party/webarena/test.raw.json"
    if subprocess.check_output(["git", "-C", rb, "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise ValueError("Unexpected ReasoningBank revision")
    subprocess.run(["git", "-C", rb, "diff", "--quiet", "HEAD", "--", "WebArena", "third_party/webarena"], check=True)
    with (source / "experiment.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = verified_baseline(source)
        links = {item: (source/item).resolve(strict=True) for item in ("toolchain", "vmlinuz-virt", "shopping-initramfs.gz")}
        settings = {"reasoning_bank": str(rb), "memt_url": memt_url, "checkpoint": str(checkpoint.resolve()),
                    "state_dir": str(state_dir.resolve()), "shopping_url": original["url"], "steps": 5,
                    "actor_tokens": 256, "lesson_reserve": 3072, "temperature": 0.7, "source_seed": 41,
                    "retry_seed": 42, "request_timeout": 180, "episode_timeout": 1200}
        model = Model(memt_url, checkpoint.resolve(), state_dir.resolve(), settings["request_timeout"])
        manifest = {"tasks": list(shopping_tasks(catalog)), "catalog_sha256": digest(catalog), "reasoning_bank": PIN,
                    "width": WIDTH, "chains_per_task": WIDTH, "roles": list(ROLES), "retries": list(RETRIES),
                    "checkpoint_identity": model.identity, "baseline_id": original["baseline_id"],
                    "settings": settings, "judge_model": MODEL}
        validate_manifest(manifest)
        path = root / "manifest.json"
        if path.exists():
            saved = read(path)
            if any(saved.get(k) != v for k, v in manifest.items()):
                raise ValueError("Existing run manifest differs from requested preparation")
        else:
            if root.exists() and any(root.iterdir()):
                raise ValueError("New run needs an empty directory")
            write(path, dict(manifest, start=now()))
        disk = source / "shopping.qcow2"
        expected = digest(disk)
        for lane in range(WIDTH):
            directory = root / "guests" / str(lane)
            directory.mkdir(parents=True, exist_ok=True)
            target = directory / "shopping.qcow2"
            receipt = directory / "baseline.json"
            lane_baseline = dict(original, url=f"http://127.0.0.1:{17910+lane}", monitor=str(directory/"qmp"),
                                 provision_sha256=expected)
            for name, src in links.items():
                link = directory/name
                if not link.is_symlink() and not link.exists():
                    link.symlink_to(src)
                if link.resolve(strict=True) != src:
                    raise ValueError(f"Replica dependency mismatch: {link}")
            if receipt.exists():
                if read(receipt) != lane_baseline or not target.is_file() or digest(target) != expected:
                    raise ValueError(f"Existing replica differs from the offline source: {target}")
                continue
            copy = directory / "shopping.qcow2.tmp"
            subprocess.run(["cp", "--reflink=auto", "--sparse=always", disk, copy], check=True)
            if digest(copy) != expected:
                raise IOError("Replica disk does not match its offline source")
            os.replace(copy, target)
            write(receipt, lane_baseline)
        freeze(root, Path(__file__).resolve().parents[3])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    runtime = Path(os.environ.get("MEMT_RUNTIME_DIR", Path.home()/".cache/mem-jiuwen"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--checkpoint", type=Path, default=runtime/"checkpoint")
    parser.add_argument("--state-dir", type=Path, default=runtime/"state")
    parser.add_argument("--memt-url", default="http://127.0.0.1:30000")
    os.umask(0o077)
    args = parser.parse_args()
    provision(args.root, checkpoint=args.checkpoint, state_dir=args.state_dir, memt_url=args.memt_url)
