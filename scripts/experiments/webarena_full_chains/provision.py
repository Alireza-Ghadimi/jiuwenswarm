"""Provision independent copies of the previously verified, offline Shopping guest."""
import argparse
import fcntl
import os
import subprocess
from pathlib import Path

from ..webarena_shopping_rsi.artifacts import digest, read, write


def provision(root: Path):
    source = root.parent / "parallel-chains-24-274/guests/0"
    original = read(source / "baseline.json")
    assert original["baseline_id"] == read(root / "manifest.json")["baseline_id"]
    if (source / "qmp").exists():
        raise RuntimeError("Replica used for provisioning must be offline")
    with (source / "experiment.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        disk = source / "shopping.qcow2"
        expected = digest(disk)
        for lane in range(10):
            directory = root / "guests" / str(lane)
            directory.mkdir(parents=True, exist_ok=True)
            receipt = directory / "baseline.json"
            if receipt.exists():
                if read(receipt).get("provision_sha256") != expected:
                    raise ValueError("Replica source identity differs")
                continue
            for item in ("toolchain", "vmlinuz-virt", "shopping-initramfs.gz"):
                link = directory / item
                if not link.exists():
                    link.symlink_to((source / item).resolve())
            copy = directory / "shopping.qcow2.tmp"
            subprocess.run(["cp", "--reflink=auto", "--sparse=always", disk, copy], check=True)
            if digest(copy) != expected:
                raise IOError("Replica disk does not match its offline source")
            os.replace(copy, directory / "shopping.qcow2")
            write(receipt, dict(original, url=f"http://127.0.0.1:{17910+lane}",
                                monitor=str(directory / "qmp"), provision_sha256=expected))
            print(f"Provisioned replica {lane+1}/10", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    os.umask(0o077)
    provision(parser.parse_args().root.resolve())
