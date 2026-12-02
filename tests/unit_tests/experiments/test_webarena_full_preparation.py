import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.experiments.webarena_full_chains import freeze, provision, run
from scripts.experiments.webarena_full_chains.protocol import RETRIES, ROLES
from scripts.experiments.webarena_shopping_rsi.artifacts import digest, identity, read, write
from scripts.experiments.webarena_shopping_rsi.reset import BASELINE, IMAGE


@pytest.fixture
def offline_store(tmp_path, monkeypatch):
    deps = tmp_path/"deps"
    rb = deps/"reasoning-bank"
    catalog = rb/"third_party/webarena/test.raw.json"
    write(catalog, [{"task_id": 900, "sites": ["reddit"]}] +
          [{"task_id": i, "sites": ["shopping"]} for i in range(187)])
    subprocess.run(["git", "init", "-q", rb], check=True)
    subprocess.run(["git", "-C", rb, "add", "."], check=True)
    subprocess.run(["git", "-C", rb, "-c", "user.name=fixture", "-c", "user.email=test@example.org",
                    "commit", "-qm", "catalog"], check=True)
    pin = subprocess.check_output(["git", "-C", rb, "rev-parse", "HEAD"], text=True).strip()
    monkeypatch.setattr(provision, "PIN", pin)
    monkeypatch.setattr(provision, "Model", lambda *args: SimpleNamespace(identity="test-checkpoint"))

    src = deps/"storefront"
    snap = {"id": "1", "name": BASELINE, "date-sec": 123, "date-nsec": 123}
    write(src/"baseline.json", {"image": IMAGE, "snapshot": BASELINE, "qemu_snapshot": snap,
                               "baseline_id": identity([snap, IMAGE]), "mutation_restored": True, "account_id": 2,
                               "state_sha256": "db-state", "monitor": str(src/"monitor.sock"),
                               "url": "http://127.0.0.1:17872"})
    write(src/"image-info.json", {"format": "qcow2", "snapshots": [snap]})
    tool = src/"toolchain/root/usr/bin/qemu-img"
    tool.parent.mkdir(parents=True)
    tool.write_text('#!/bin/sh\ntest "$1" = info && cat "$(dirname "$3")/image-info.json"\n')
    tool.chmod(0o700)
    for name in ("shopping.qcow2", "vmlinuz-virt", "shopping-initramfs.gz"):
        (src/name).write_bytes(name.encode())
    return src, tmp_path/"new-run", {"checkpoint": tmp_path/"checkpoint", "state_dir": tmp_path/"state",
                                     "memt_url": "http://127.0.0.1:30000"}


def test_clean_prepare_resumes_partial_clones_and_freezes_only_after_all_ten(offline_store, monkeypatch):
    src, root, kwargs = offline_store
    original_run = subprocess.run
    def interrupt_copy(cmd, **options):
        if cmd[0] == "cp" and Path(cmd[-1]).parent.name == "3":
            raise OSError("interrupted copy")
        return original_run(cmd, **options)
    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", interrupt_copy)
        with pytest.raises(OSError, match="interrupted copy"):
            provision.provision(root, **kwargs)
    assert len(list((root/"guests").glob("*/baseline.json"))) == 3
    assert not (root/"launch-ready.json").exists()
    manifest = read(root/"manifest.json")
    assert manifest["tasks"] == list(range(187))
    assert manifest["roles"] == list(ROLES) and manifest["retries"] == list(RETRIES)
    expected = digest(src/"shopping.qcow2")
    provision.provision(root, **kwargs)
    assert (root/"launch-ready.json").is_file()
    assert not list(root.glob("task-*")) and not (root/"progress.json").exists()
    for slot in range(10):
        lane = root/"guests"/str(slot)
        assert read(lane/"baseline.json")["provision_sha256"] == digest(lane/"shopping.qcow2") == expected
        assert (lane/"shopping.qcow2").stat().st_ino != (src/"shopping.qcow2").stat().st_ino
        assert (lane/"shopping-initramfs.gz").resolve() == src/"shopping-initramfs.gz"
    provision.provision(root, **kwargs)
    assert read(root/"manifest.json") == manifest
    (root/"guests/3/shopping.qcow2").unlink()
    with pytest.raises(ValueError, match="Existing replica differs"):
        provision.provision(root, **kwargs)


def test_prepare_rejects_live_or_mismatched_store_before_publishing(offline_store):
    src, root, kwargs = offline_store
    monitor = src/"monitor.sock"
    monitor.touch()
    with pytest.raises(RuntimeError, match="Stop the storefront"):
        provision.provision(root, **kwargs)
    monitor.unlink()
    write(src/"image-info.json", {"format": "qcow2", "snapshots": []})
    with pytest.raises(ValueError, match="verified Shopping snapshot"):
        provision.provision(root, **kwargs)
    assert not root.exists()


@pytest.mark.parametrize(("field", "bad"), [
    ("roles", list(RETRIES)), ("roles", list(ROLES[:-1])), ("roles", [*ROLES[:-1], "unknown"]),
    ("retries", list(RETRIES[:-1])), ("retries", [*RETRIES[:-1], RETRIES[0]]),
    ("retries", list(ROLES)), ("width", 9), ("chains_per_task", 1), ("tasks", [0]*187),
])
def test_invalid_protocol_rejected_by_freeze_and_worker_before_launch(tmp_path, field, bad):
    manifest = {"tasks": list(range(187)), "width": 10, "chains_per_task": 10,
                "roles": list(ROLES), "retries": list(RETRIES)}
    manifest[field] = bad
    write(tmp_path/"manifest.json", manifest)
    with pytest.raises(ValueError, match="Expected"):
        freeze.freeze(tmp_path, Path.cwd())
    with pytest.raises(ValueError, match="Expected"):
        run.main(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json"]


def test_interrupted_software_release_recovers_with_the_same_contents(offline_store, monkeypatch):
    src, root, options = offline_store
    original = freeze.write
    def interrupt_marker(path, value):
        if path.name == "launch-ready.json":
            raise OSError("release interrupted")
        original(path, value)
    with monkeypatch.context() as patch:
        patch.setattr(freeze, "write", interrupt_marker)
        with pytest.raises(OSError, match="release interrupted"):
            provision.provision(root, **options)
    assert (root/"software").is_dir() and not (root/"launch-ready.json").exists()
    write(root/"software.partial"/"partial.json", {"from": "interrupted copy"})
    provision.provision(root, **options)
    assert list(root.glob("interrupted/release/*/software.partial/partial.json"))
    assert read(root/"launch-ready.json")["manifest_sha256"] == digest(root/"manifest.json")
    assert not list(root.glob("task-*"))
