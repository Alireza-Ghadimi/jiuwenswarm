"""One private storefront and one ordered sequence of treatments per chain."""
import contextlib
import fcntl
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from ..webarena_parallel_chains.extractor_model import ChatGPTExtractorModel
from ..webarena_parallel_chains.proxy import storefront_proxy
from ..webarena_parallel_chains.worker import SynchronizedBrowser, decode_lessons
from ..webarena_shopping_rsi import harness, lessons
from ..webarena_shopping_rsi.__main__ import deadline
from ..webarena_shopping_rsi.artifacts import SOURCE, canonical, digest, identity, now, read, records, stage, verify, write
from .completion import measurement_hashes, ready_to_complete
from .recovery import archive_partial, ensure_serving_copy, reconcile_writer, refresh_native, restore_closed_episode, restore_reply
from .store import LaneStore
from .login import authenticate
from .scoring import MODEL, grade


@contextlib.contextmanager
def lane_integration(integration, origin, port):
    """Route Chromium and the pinned evaluator's Python Shopping API calls to the same guest."""
    original_env = integration.env
    original_task = integration.task
    original_send = requests.Session.send
    with storefront_proxy(origin, port) as proxy:
        def env(*args, **kwargs):
            return original_env(*args, **kwargs, pw_chromium_kwargs={"proxy":proxy}, pw_context_kwargs={"proxy":proxy})
        def send(session, request, **kwargs):
            if urlsplit(request.url).netloc == urlsplit(origin).netloc:
                kwargs["proxies"] = {"http":proxy["server"]}
            return original_send(session, request, **kwargs)
        class AuthenticatedTask(original_task):
            def setup(self, page):
                instance = self.webarena_instance
                instance.ui_login = lambda site, page: authenticate(instance, site, page, origin, port)
                return super().setup(page)

        integration.task = AuthenticatedTask
        integration.env = env
        requests.Session.send = send
        try:
            yield
        finally:
            integration.task = original_task
            integration.env = original_env
            requests.Session.send = original_send


class Browser(SynchronizedBrowser):
    def __init__(self, out, reference, port, role, release_warmup):
        super().__init__(out, reference, port, None, role)
        self.release_warmup = release_warmup

    def check_start(self, tokens):
        # Concurrent chains may arrive at the shared task reference together.
        with self.reference.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            observed = {"token_hash": identity(list(tokens)), "tokens": len(tokens)}
            if not self.reference.exists():
                write(self.reference, observed)
            reference = read(self.reference)
        write(self.folder/"first_input.json", dict(observed, reference_hash=reference["token_hash"],
              reference_tokens=reference["tokens"], matches_reference=observed["token_hash"] == reference["token_hash"],
              policy="informational"))
        self.release_warmup()


class Chain:
    def __init__(self, root, manifest, model, integration, args, task, repeat, reset_slots, gpt_slots, lane=None):
        self.root, self.manifest, self.model, self.integration = root, manifest, model, integration
        self.args, self.task, self.repeat = args, task, repeat
        self.lane = repeat - 1 if lane is None else lane
        self.port = 17910 + self.lane
        self.guest = root / "guests" / str(self.lane)
        self.store = LaneStore(f"http://127.0.0.1:{self.port}", self.guest/"qmp", self.guest/"baseline.json")
        self.case = root/f"task-{task['task_id']}"/f"chain-{repeat:02}"
        self.case.mkdir(parents=True, exist_ok=True)
        self.base = {"manifest":identity(manifest),"task":identity(task),"chain":repeat}
        self.reset_slots, self.gpt_slots = reset_slots, gpt_slots
        self.errors = {}

    def record(self, name, inputs, operation):
        folder = self.case/name
        key = dict(self.base, stage=name, **inputs)
        old = None
        for attempt in range(3):
            try:
                if folder.exists() and not (folder/"complete.json").exists():
                    old = archive_partial(self.root, folder)
                elif not folder.exists() and old is None:
                    # Restart between moving a failed attempt and creating its replacement.
                    saved = self.root/"interrupted"/folder.relative_to(self.root)
                    if saved.exists():
                        old = max(saved.iterdir(), key=lambda path: int(path.name))

                def perform(out):
                    if old and (old/"started.json").is_file() and read(old/"started.json")["input_hash"] == identity(key):
                        if name in ("judge", "extractor") and restore_reply(old, out, self.task):
                            return
                        if name in self.manifest["roles"] and restore_closed_episode(old, out):
                            return
                    if name in ("encoding", "raw_experience"):
                        if old:
                            previous = old
                            origin = old/"recovery_origin.json"
                            if origin.is_file() and not any((old/f).exists() for f in
                                    ("publication_intent.json", "encoding_receipt.json", "uncertain_write.json")):
                                previous = Path(read(origin)["previous"])
                            write(out/"recovery_origin.json", {"previous": str(previous)})
                            refresh_native(self.model)
                            raw = name == "raw_experience"
                            document = self.case/SOURCE/"trajectory.jsonl" if raw else self.case/"extractor/lessons.txt"
                            prefix = f"shopping-full-{self.task['task_id']}-{self.repeat}-{name}-"
                            if reconcile_writer(self.model, previous, out, document, raw, prefix):
                                return
                        else:
                            refresh_native(self.model)
                    operation(out)
                stage(folder, key, True, perform)
                self.errors.pop(name, None)
                return True
            except Exception as exc:
                self.errors[name] = f"{type(exc).__name__}: {str(exc)[:600]}"
                if (folder/"complete.json").exists():
                    break
                if attempt < 2:
                    time.sleep(2)
        return False

    def episode(self, role, payload=None, receipt=None):
        inputs = {"payload":identity(payload) if payload else None,
                  "snapshot":receipt["sha256"] if receipt else None}
        if role != SOURCE:
            inputs["source"] = identity(verify(self.case/SOURCE))
        def perform(out):
            with contextlib.ExitStack() as warmup:
                warmup.enter_context(self.reset_slots)
                start = time.monotonic()
                with deadline(self.args.episode_timeout):
                    return run_browser(out, warmup, start)

        def run_browser(out, warmup, start):
            refresh_native(self.model)
            write(out/"reset_receipt.json",dict(self.store.restore(),replica=self.lane))
            if receipt:
                archive = self.case/"encoding/lesson.safetensors" if role == "tensor_lessons" else self.case/"raw_experience/experience.safetensors"
                ensure_serving_copy(self.model, archive, receipt)
            with self.model.reader(out,True,receipt) as session:
                write(out/"actor.json",{"session":session.id,"opened":now(),"role":role,"lane":self.lane})
                expected = read(self.case/SOURCE/"browser_start.json") if role != SOURCE else None
                control = Browser(out,self.case.parent/"reference.json",self.port,role,warmup.close)
                harness.episode(self.integration,self.model,session,out,self.task,role,payload,
                                self.args.source_seed if role==SOURCE else self.args.retry_seed,
                                self.args,expected_start=expected,control=control,started_clock=start)
            write(out/"closed.json",{"at":now()})
        try:
            ok = self.record(role, inputs, perform)
        finally:
            self.store.pause()
        if ok:
            self.errors.pop(role,None)
            folder = self.case/role
            if not (folder/"metrics.json").exists():
                result = read(folder/"result.json")
                calls = records(folder/"requests.jsonl")
                hard = read(folder/"official_evaluation.json")
                write(folder/"metrics.json",{"hard":hard["reward"],"hard_status":hard["status"],
                      "soft":None,"fuzzy":None,"rounds":len(calls)-result["parser_repairs"],
                      "generated_tokens":sum(c["output_tokens"] for c in calls),
                      "seconds":result["completion_seconds"],"format_repairs":result["parser_repairs"]})
            # Completed native audits already recorded the checksums/flags. Only remove our
            # private, reproducible audit export, never either frozen memory archive.
            audit = read(folder/"memory_audit.json")
            if audit.get("unchanged_flags") and audit.get("read_only_export","").startswith("shopping-audit-"):
                (self.model.state_dir/Path(audit["read_only_export"]).name).unlink(missing_ok=True)
        return ok

    def archive(self, name, document, raw):
        def encode(folder):
            self.model.encode(document.read_bytes().decode("utf-8"), folder,
                              f"full-{self.task['task_id']}-{self.repeat}-{name}",raw_experience=raw,track_writer=True)
            receipt = read(folder/"encoding_receipt.json")
            if receipt["payload_sha256"] != digest(document) or not receipt["restored"] or not receipt["tensors"]:
                raise ValueError("Snapshot verification failed")
        inputs = {"document": digest(document)}
        if not (self.case/name/"complete.json").exists() or "tracked_writer" in read(self.case/name/"started.json")["inputs"]:
            inputs["tracked_writer"] = True
        if self.record(name,inputs,encode):
            self.errors.pop(name,None)
            return read(self.case/name/"encoding_receipt.json")
        return None

    def source_judgment(self, source, judge):
        inputs = {"source": identity(verify(source))}
        if not (judge/"complete.json").exists() or "judge_model" in read(judge/"started.json")["inputs"]:
            inputs["judge_model"] = MODEL

        def evaluate(folder):
            with self.gpt_slots:
                lessons.judge(ChatGPTExtractorModel(MODEL), folder, source, self.task,
                              self.args.source_seed, evidence_model=self.model)
        return self.record("judge", inputs, evaluate)

    def run(self):
        if self.store.check()["baseline_id"] != self.manifest["baseline_id"]:
            raise ValueError("Incorrect baseline")
        if not self.episode(SOURCE):
            return
        source, judge, extractor = [self.case/key for key in (SOURCE,"judge","extractor")]
        raw = self.archive("raw_experience",source/"trajectory.jsonl",True)
        payload = lesson = None
        if self.source_judgment(source, judge):
            self.errors.pop("judge",None)
            def extract(folder):
                with self.gpt_slots:
                    try:
                        lessons.extract(ChatGPTExtractorModel(MODEL),folder,judge,self.task,self.args.source_seed,decode_lessons)
                    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                        raise ConnectionError("ChatGPT extractor transport failed before a valid response") from exc
            if self.record("extractor",{"judge":identity(verify(judge))},extract):
                self.errors.pop("extractor",None)
                payload = (extractor/"lessons.txt").read_bytes().decode("utf-8")
                if payload != canonical(read(extractor/"lessons.json")["items"]):
                    raise ValueError("Frozen lesson text differs")
                lesson = self.archive("encoding",extractor/"lessons.txt",False)
        roles = self.manifest["retries"]
        k = (self.manifest["tasks"].index(self.task["task_id"])+self.repeat-1) % len(roles)
        order = roles[k:]+roles[:k]
        write(self.case/"order.json",order)
        for role in order:
            receipt = {"tensor_lessons":lesson,"experience_tensor":raw}.get(role)
            if (role=="text_lessons" and payload is None) or (role.endswith("tensor") or role=="tensor_lessons") and receipt is None:
                self.errors[role] = "Required upstream artifact unavailable"
                continue
            self.episode(role,payload if role=="text_lessons" else None,receipt)

    def score(self):
        for role in self.manifest["roles"]:
            folder = self.case/role
            path = folder/"metrics.json"
            if not path.exists():
                continue
            metrics = read(path)
            for name in ("soft","fuzzy"):
                if metrics.get(name) is not None and (folder/f"gpt-{name}.json").is_file():
                    continue
                for attempt in range(3):
                    try:
                        with self.gpt_slots:
                            metrics[name] = grade(folder,self.task,name)
                        write(path,metrics)
                        break
                    except Exception as exc:
                        if attempt == 2:
                            self.errors[f"{role}.{name}"] = f"{type(exc).__name__}: {str(exc)[:500]}"
                        else:
                            time.sleep(5 * (attempt+1))

    def finish(self):
        self.score()
        # Frozen archives survive completion. Keep native published copies for partial chains.
        complete = not self.errors and ready_to_complete(self.case, self.manifest["roles"])
        if not complete and not self.errors:
            self.errors["validation"] = "Incomplete or inconsistent stage, metric or grading receipt"
        marker = {"status": "complete" if complete else "blocked", "reason": self.errors, "at": now(),
                  "scored_episodes": sum((self.case/r/"metrics.json").exists() for r in self.manifest["roles"])}
        if complete:
            seal = self.case/"measurements.json"
            if not seal.exists():
                write(seal, measurement_hashes(self.case, self.manifest["roles"]))
            marker["measurements_sha256"] = digest(seal)
        write(self.case/"chain.json", marker)
        if complete:
            for name in ("encoding","raw_experience"):
                folder = self.case/name
                receipt = read(folder/"encoding_receipt.json")
                archive = folder/("lesson.safetensors" if name=="encoding" else "experience.safetensors")
                if digest(archive)==receipt["sha256"]:
                    filename = Path(receipt["native"]["path"]).name
                    if filename.startswith("shopping-full-"):
                        (self.model.state_dir/filename).unlink(missing_ok=True)
