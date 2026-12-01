"""Restore a dedicated user-service VM and verify authenticated Magento data."""
import json
import re
import socket
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

from .artifacts import identity, now, read, write

GUEST = "webarena-shopping-rsi"
BASELINE = "shopping-clean-v1"
IMAGE = "am1n3e/webarena-verified-shopping@sha256:3e8cb9b945ea9b1c94ab26dba53e8d12dd0406abbf4bf686fd3bb2b6a5908feb"


def qmp(path: Path, port: int, hmp: str | None = None) -> dict:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(180)
        sock.connect(str(path))
        with sock.makefile("rwb") as io:
            if "QMP" not in json.loads(io.readline()):
                raise ValueError("Expected QEMU monitor")
            def command(name: str, args: dict):
                io.write(json.dumps({"execute": name, "arguments": args}).encode() + b"\n")
                io.flush()
                while True:
                    reply = json.loads(io.readline())
                    if "error" in reply:
                        raise RuntimeError(str(reply["error"]))
                    if "return" in reply:
                        return reply["return"]
            command("qmp_capabilities", {})
            if command("query-name", {})["name"] != GUEST:
                raise ValueError("Expected dedicated Shopping guest")
            forwarding = command("human-monitor-command", {"command-line": "info usernet"})
            if not re.search(rf"TCP\[HOST_FORWARD\].*127\.0\.0\.1\s+{port}\s+\S+\s+80\b", forwarding):
                raise ValueError("Shopping endpoint is not forwarded by this dedicated guest")
            if hmp:
                reply = command("human-monitor-command", {"command-line": hmp})
                if reply.strip():
                    raise RuntimeError(reply)
            status = command("query-status", {})
            for block in command("query-block", {}):
                image = block.get("inserted", {}).get("image", {})
                for snapshot in image.get("snapshots", []):
                    if snapshot["name"] == BASELINE:
                        status["baseline"] = {k: snapshot[k] for k in ("id", "name", "date-sec", "date-nsec")}
            return status


class Store:
    def __init__(self, url: str, qmp_path: Path, baseline: Path):
        parsed = urlparse(url)
        if parsed.hostname != "127.0.0.1" or parsed.scheme != "http" or not parsed.port:
            raise ValueError("Expected loopback endpoint of dedicated VM")
        self.url = url.rstrip("/")
        self.port = parsed.port
        self.monitor = qmp_path
        self.baseline = baseline

    def customer(self):
        from webarena.browser_env.env_config import ACCOUNTS
        account = ACCOUNTS["shopping"]
        response = requests.post(self.url + "/rest/V1/integration/customer/token",
                                 json={"username": account["username"], "password": account["password"]}, timeout=60)
        response.raise_for_status()
        client = requests.Session()
        client.headers["Authorization"] = "Bearer " + response.json()
        return client

    def profile(self, client) -> dict:
        response = client.get(self.url + "/rest/V1/customers/me", timeout=60)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def state(profile: dict) -> dict:
        return {k: profile[k] for k in ("id", "email", "firstname", "lastname", "addresses", "group_id")}

    def check(self) -> dict:
        receipt = read(self.baseline)
        if (receipt["url"] != self.url or receipt["monitor"] != str(self.monitor.resolve())
                or receipt["image"] != IMAGE or not receipt["mutation_restored"]):
            raise ValueError("Reset identity mismatch")
        if qmp(self.monitor, self.port).get("baseline") != receipt["qemu_snapshot"]:
            raise ValueError("Live VM snapshot does not match the frozen reset receipt")
        return receipt

    def restore(self) -> dict:
        receipt = self.check()
        start = time.monotonic()
        qmp(self.monitor, self.port, "loadvm " + BASELINE)
        with self.customer() as client:
            profile = self.profile(client)
        state_hash = identity(self.state(profile))
        if state_hash != receipt["state_sha256"]:
            raise ValueError("Restored Magento account state differs from verified baseline")
        return {"restored": now(), "seconds": time.monotonic()-start, "command": "loadvm " + BASELINE,
                "image": IMAGE, "state_sha256": state_hash, "baseline_id": receipt["baseline_id"],
                "account_id": profile["id"]}

    def prepare(self) -> None:
        if self.baseline.exists():
            raise ValueError("A verified baseline already exists")
        current = qmp(self.monitor, self.port)
        if current.get("baseline"):
            qmp(self.monitor, self.port, "loadvm " + BASELINE)
        with self.customer() as client:
            initial = self.profile(client)
        if not current.get("baseline"):
            current = qmp(self.monitor, self.port, "savevm " + BASELINE)
        snapshot = current["baseline"]
        candidate = dict(self.state(initial), firstname="WebArenaResetCanary")
        try:
            with self.customer() as client:
                response = client.put(self.url + "/rest/V1/customers/me", json={"customer": candidate}, timeout=60)
                response.raise_for_status()
                if self.profile(client)["firstname"] != candidate["firstname"] or initial["firstname"] == candidate["firstname"]:
                    raise ValueError("Magento database mutation did not take effect")
        finally:
            qmp(self.monitor, self.port, "loadvm " + BASELINE)
        with self.customer() as client:
            if self.state(self.profile(client)) != self.state(initial):
                raise ValueError("Magento mutation survived reset")
        stamp = now()
        write(self.baseline, {"url": self.url, "monitor": str(self.monitor.resolve()), "image": IMAGE,
                              "snapshot": BASELINE, "qemu_snapshot": snapshot, "time": stamp,
                              "baseline_id": identity([snapshot, IMAGE]),
                              "account_id": initial["id"], "state_sha256": identity(self.state(initial)),
                              "mutation": "customer.firstname", "mutation_restored": True})
