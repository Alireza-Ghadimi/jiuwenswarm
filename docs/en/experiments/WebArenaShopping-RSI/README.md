# WebArena Shopping same-task retry adaptation

The runner uses a separate source attempt, one frozen proxy judgment and up to three lessons per task. It rotates the three retry conditions across tasks. Run from the JiuwenSwarm repository root on the local Linux inference host. The browser, native model and QEMU monitor must all be local to the runner. Runtime artifacts default to a private directory under ~/Documents/WebArenaShopping-RSI.

## GB10 setup

The installed experiment Python is ~/Documents/WebArenaShopping-RSI/deps/venv/bin/python. It shares the existing MemT client and checkpoint tokenizer. Its BrowserGym and Playwright packages are isolated from the inference service.

~~~bash
export RSI_DIR="$HOME/Documents/WebArenaShopping-RSI"
cd "$RSI_DIR/implementation"
export RSI_MODULE=scripts.experiments.webarena_shopping_rsi
export PYTHONPATH=.
source "$RSI_DIR/deps/venv/bin/activate"
python -m "$RSI_MODULE" smoke --run-id selection --dry-run
~~~

On a fresh GB10 with the same MemT installation and Python 3.12, prepare the companion checkout and environment once. The local environment uses BrowserGym's declared Playwright version. Its Chromium download is build 1117.

~~~bash
mkdir -p "$RSI_DIR/deps"
git clone https://github.com/google-research/reasoning-bank "$RSI_DIR/deps/reasoning-bank"
git -C "$RSI_DIR/deps/reasoning-bank" checkout --detach ed80611788292ea739f1effd31f16c53823b8a0d
python3.12 -m venv "$RSI_DIR/deps/venv"
source "$RSI_DIR/deps/venv/bin/activate"
python - <<'PY'
import site
from pathlib import Path
base = Path.home()/".cache/mem-jiuwen/memt-venv/lib/python3.12/site-packages"
(Path(site.getsitepackages()[0])/"memt-base.pth").write_text(f"import site; site.addsitedir({str(base)!r})\n")
PY
python -m pip install browsergym-core==0.14.1 browsergym-experiments==0.14.1 browsergym-webarena==0.14.1 langchain-core joblib google-genai pytest
# Remove only overlay copies that shadow the installed native tokenizer.
python - <<'PY'
import importlib.metadata, subprocess, sys
from pathlib import Path
for name in ("transformers", "huggingface-hub"):
    package = importlib.metadata.distribution(name)
    if Path(package.locate_file("")).resolve().is_relative_to(Path(sys.prefix).resolve()):
        subprocess.run([sys.executable,"-m","pip","uninstall","-y",name],check=True)
PY
python -m playwright install chromium
~~~

## Storefront and reset

This deployment runs the real Magento storefront in a private, x86-64 QEMU guest under a systemd user service. The GB10 runs ARM64. Provisioning reads a pinned WebArena-Verified image directly from its registry and builds a private boot disk. The storefront uses the benchmark product catalog and accounts. The Verified image resizes product images and includes an optional auto-login module. The experiment uses BrowserGym's UI login. Its isolated guest has restricted networking and exposes only the loopback storefront. QEMU's local Unix monitor owns the full application/database snapshot. [WebArena-Verified Shopping image](https://github.com/ServiceNow/webarena-verified/tree/main/dev/environments/docker/sites/shopping)

The following provisioning command requires an empty directory. Reuse a built disk for subsequent runs. The kernel, initramfs and image hashes are pinned in the provisioning script. Temporary build files can occupy tens of gigabytes.

~~~bash
export RSI_SCRIPTS="$PWD/scripts/experiments/webarena_shopping_rsi"
export RSI_GUEST="$RSI_DIR/deps/storefront"
mkdir -p "$RSI_GUEST"
(cd "$RSI_GUEST" && bash "$RSI_SCRIPTS/provision-storefront.sh")
systemd-run --user --unit=webarena-shopping-rsi --working-directory="$RSI_GUEST" \
    /bin/bash "$RSI_SCRIPTS/serve-guest.sh" 17872 "$RSI_GUEST/monitor.sock"
export WA_SHOPPING=http://127.0.0.1:17872
~~~

Wait for Magento and its database to serve requests. Inspect the user unit and private guest.log if startup fails. Create the baseline once on this dedicated instance. Preparation checks QEMU's guest name and loopback port mapping, saves the VM, changes the benchmark customer's first name via Magento, verifies the mutation, restores the VM and reads the original customer data back. Each episode restores the verified snapshot, checks the account data, and logs into a fresh browser context. The actor receives the task and current browser observations. The official evaluator reads the final state before the next reset.

~~~bash
python -m "$RSI_MODULE" prepare-reset --run-id setup
~~~

The full controller uses the verified reset receipt directly. The following optional commands exercise the separate three-task smoke runner.

~~~bash
python -m "$RSI_MODULE" preflight --run-id smoke-01
python -m "$RSI_MODULE" smoke --run-id smoke-01 --steps 5 --actor-tokens 256
python -m "$RSI_MODULE" report --run-id smoke-01
~~~

For staged execution use collect, extract, encode and retry with the same run ID, task selection and settings. Use --tasks 21 47 96 to declare those IDs explicitly and --conditions tensor_lessons to request a single retry arm. --resume verifies every completed input/output receipt. A partial stage or uncertain transaction requires inspection. A new run ID creates new independent provenance. Do not delete a completed judgment or lesson to obtain a different result. The report stage works offline.

~~~bash
python -m "$RSI_MODULE" smoke --run-id smoke-01 --steps 5 --actor-tokens 256 --resume
python -m "$RSI_MODULE" native-probe --run-id independent-native-check
python -m pytest -q --confcutdir=tests/unit_tests/experiments -o addopts= tests/unit_tests/experiments/test_webarena_shopping_rsi.py
~~~

## Harness and evidence

- ReasoningBank revision ed80611788292ea739f1effd31f16c53823b8a0d supplies 187 Shopping-only tasks and the patched evaluator. The first sorted tasks with distinct templates are 21, 47 and 96. Task selection happens before inference. [Pinned ReasoningBank tree](https://github.com/google-research/reasoning-bank/tree/ed80611788292ea739f1effd31f16c53823b8a0d/WebArena)
- The runner imports the legacy GenericAgent observation processor, dynamic MainPrompt, BID/chat action descriptions and parser. Its private copy of the pinned sources preserves license headers. Two import-time patches remove unused cloud actor initialization and gate the fuzzy evaluator provider. Other sites get reserved .invalid hostnames to satisfy BrowserGym's configuration contract. Task IDs must belong exclusively to Shopping. The benchmark string and DOM evaluators are unchanged. Fuzzy scoring that calls Gemini 2.5 Pro yields an unavailable score.
- The provider formats the reconstructed message roles once for each native query. The model requests log actual input/output token IDs, seed, sampling, server request ID, cache tokens when advertised and latency. All decisions share one fixed task-history budget. The text arm retains the exact serialized payload in every system message. Repairs reuse the current decision's prompt and append only the answer and format error. Native writes stay disabled throughout actor, judge and extractor inference.
- Upstream judge and extraction instructions are adapted to English JSON. The extractor sees the source trajectory and frozen proxy judgment. Original and bounded observations, raw responses, parser results, literal overlap and hashes are private artifacts. The canonical payload preserves field values, order, internal whitespace and a final LF. The writer ingests this entire document in a single call. The model's native document framing differs from chat system framing.
- A fresh verifier imports the published snapshot. Each evaluation session compares the native worker transaction and commit receipts before and after the trajectory. An export of the published state omits the transaction argument and preserves pending actor history. The tensor arm checks native payload and master checksums, and empty arms inspect the absence of tensor keys. Seed requests reach the server. SGLang 0.5.16 gates per-request seeded sampling on deterministic inference, which is disabled on this GB10 service.
- Per-run manifest.json freezes task/config hashes, software identities, budgets, order and checkpoint download metadata. Source and retry directories contain separate official evaluation, exact requests, raw trajectory, reset receipt, browser-start checks and live memory audit. lessons holds distinct judge and extractor stages. snapshots holds the archived immutable tensor and export receipt. Failed stages retain their inputs and error. summary.csv and REPORT.md use complete official retry pairs and list missing observations. Local serving time and tokens measure costs; no paid evaluator runs.
- The native-probe stage uses a fixed illustrative lesson and real MemT sessions. Its results are independent of Shopping outcomes. The smoke sample measures plumbing and does not support a generalization or statistical superiority claim.

## Cohort and browser controls

The Shopping queue verifies the smoke-stage receipts, source and retry evaluations, lesson identities, native memory isolation and database reset before running the catalog. It freezes lessons per task and resumes stages by their input and output hashes. The parallel study runner can use independently provisioned storefront replicas. Both require a new run directory and baseline when provisioning from scratch.

The observation controls wait for Magento customer data and the accessibility tree to settle. They map stable action identifiers back to the current browser page.

## GPT fuzzy scoring of saved answers

For a Shopping task using WebArena's unachievable-reason fuzzy rule, run the command below with a ChatGPT-authenticated Codex CLI. It reads completed episode receipts and reconstructs the answer passed to the official evaluator. BrowserGym supplies `whatever` when the final chat message is from the user. The scorer sends the task, reference reason and distinct normalized answers in a single blinded batch. It caches validated judgments and writes a separate score table under the experiment run.

~~~bash
python -m scripts.experiments.webarena_parallel_chains.gpt_fuzzy \
    "$RUN_DIR" "$RSI_DIR/deps/reasoning-bank/third_party/webarena/test.raw.json" --task 24
~~~

## Stronger extractor and a raw-experience memory archive

The extractor uses the existing successful/failed source prompts, observable evidence, frozen MemT judgment, lesson validation and single format repair. Only its model call goes to GPT-6.2 Sol via the existing ChatGPT Codex login. The CLI controls GPT sampling and generation length. Its receipt logs the requested native settings separately from actual usage. The actor and judge remain local MemT sessions. The primary comparison is the mean within-repeat difference between tensor and text retry scores.

Every chain writes the following two artifacts using independent native writer and restore-verifier sessions.

- `raw_experience/experience.safetensors` encodes the exact UTF-8 contents of the source's `trajectory.jsonl`, including observations, actions and browser errors. Its encoding receipt identifies the source document and the archived tensor by SHA-256.
- `encoding/lesson.safetensors` encodes the canonical `extractor/lessons.txt`. Only this archive initializes the tensor retry. The text retry receives the same bytes in its system prompt. The no-lesson and text sessions start with empty native state.

The experiment directory contains per-chain results, `summary.json` with paired differences, and `verification.json` with tensor identities and request overlap. Local tensors and browser traces stay in the private experiment directory.

## Full Shopping benchmark with ten independent chains

The full controller uses all 187 single-site Shopping tasks in the pinned catalog. Each task has ten independent chains, each with one fresh source and four sequential retries. The ten chains can overlap. Each chain owns one writable Magento replica and restores its database snapshot before every actor episode. BrowserGym and the official evaluator see the canonical storefront origin through that replica's private proxy. The Ubuntu arm64 nbdkit memory plugin stores temporary guest RAM with its zstd allocator. nbdfuse exposes it to QEMU. Idle replicas pause outside browser work. The capacity test mutates an authenticated account on one replica, checks all ten accounts, restores the original account, then measures ten outstanding native requests from distinct authenticated browser workers. The receipt measures request overlap at the client.

| Episode | Text in the prompt | Initial native memory |
|---|---|---|
| Source | Common task prompt | Empty |
| No-lesson retry | Common task prompt | Empty |
| Text retry | Common task prompt plus frozen lesson bytes | Empty |
| Lesson tensor retry | Common task prompt | MemT encoding of the same lesson bytes |
| Experience tensor retry | Common task prompt | MemT encoding of the exact source trajectory |

For production browser setup, the worker submits Magento's customer login form with its server-issued form key and the benchmark account. It imports the resulting session cookies into a fresh Chromium context, then verifies the authenticated customer and private replica from the browser. Two cold starts at a time hold permits through the first verified model input. All ten chains can act concurrently after initialization. The worker rotates the four retry positions across tasks and repeats. The source always runs first. The actor retains the pilot settings of temperature 0.7, source seed 41, retry seed 42, five decision rounds and a 256-token cap per request. Each chain has its own extractor input and two tensor archives. The existing extraction agent calls GPT-6.2-sol through the ChatGPT login. New source judgments use GPT-6.2-sol through the same ChatGPT login and see only the source evidence. The existing MemT tokenizer prepares the bounded evidence locally. The judge, extractor and two outcome graders each use independent GPT sessions with provider-managed sampling. Verified judgments and lessons created with the earlier MemT judge keep their recorded provenance. The local report groups complete chains by source judge.

Each episode directory has six metrics in `metrics.json`. The official reward is nullable when the pinned evaluator requires the unavailable Gemini provider. The two independent, treatment-blind GPT-6.2-sol sessions grade task completion from the submitted answer or final storefront evidence. The partial score averages rubric components, each in quarter-point increments. The fuzzy score is a binary judgment of the whole task. Actor rounds exclude formatting repairs. Generated-token totals include those repairs. The wall clock starts when the episode acquires its reset slot and stops after official evaluation. It excludes queueing for that slot, extraction, encoding and GPT scoring. Each grader saves its evidence, verdict and usage.

The watcher writes `STATUS.md`, `TASK-SCORES.md` and `watcher-summary.json` in the private run directory. Each task has per-condition means for all six measurements and within-chain paired differences for hard, partial and fuzzy scores. Each cell gives its own count of available observations or pairs. Blocked and unverified chains appear in diagnostics. Only validated chains advance progress and contribute to the per-task tables. The watcher publishes `WATCHER-FINAL.md` when all 1,870 chains validate. Reports are local only.

The full controller records each authenticated, settled browser's normalized first-input hash, its token count and its agreement with the task reference in `first_input.json`. Hash differences are accepted. Authentication, task identity, storefront baseline, source URL/title/customer and per-replica routing still have to pass. The official evaluator retains its original matching rules.

The scheduler uses ten fixed slots per catalog task. A complete slot requires the source, four retries, both verified encodings, a source judgment, a frozen extraction and all five sets of metrics and GPT receipts. Valid zero scores count. An official provider-dependent result can be explicitly unavailable, which is excluded from hard-score means. Completed slots are kept. Incomplete slots return with bounded backoff while other eligible tasks proceed. The private run directory retains previous chain markers under `task-*/chain-*/blocker-history/`, incomplete stage evidence under `interrupted/` and the latest retry state in `task-*/retry-state.json`. Native writes can resume after their publication is reconciled.

The controller and watcher verify each completed stage against its saved inputs and file hashes, including both tensor archives and the source or lesson document each encodes. New completions also seal all five sets of measurements and GPT receipts. On resume, a stale final marker and locally published final reports are archived. The affected slots reopen and retain their frozen evidence.

### Prepare a fresh full run on the GB10

Use the implementation checkout at `$RSI_DIR/implementation`. First build the canonical storefront and run `prepare-reset` as described under **Storefront and reset**. Confirm its `preflight.json` has an empty `blockers` array. The verified receipt is `$RSI_DIR/deps/storefront/baseline.json`. The existing native MemT service supplies its checkpoint identity. The host needs space for ten independent sparse copies of the offline disk.

~~~bash
export RSI_DIR="$HOME/Documents/WebArenaShopping-RSI"
cd "$RSI_DIR/implementation"
source "$RSI_DIR/deps/venv/bin/activate"
export PYTHONPATH=.
export RUN_DIR="$RSI_DIR/full-chains-01"
systemctl --user stop webarena-shopping-rsi.service
python -m scripts.experiments.webarena_full_chains.provision "$RUN_DIR"
~~~

Preparation reads the pinned Shopping catalog, verifies the offline QEMU snapshot, writes the full manifest and checks each clone against the canonical disk. It publishes `launch-ready.json` after all ten clones and the software release are complete. Repeating the preparation command before launch resumes an interrupted copy and verifies completed copies. Once guests have used their writable disks, use the controller to resume the run.

The compressed-memory guest launcher uses the arm64 builds of `nbdkit`, `libnbd-bin`, and `libnbd0` extracted under `$RSI_DIR/deps/volatile-ram/root`. The host supplies `fusermount3` and `/dev/fuse`. Guest RAM disappears at shutdown. The site's verified database snapshot stays in the replica's qcow2 volume. This deployment runs as systemd user services.


To install the compressed-memory tools in the private dependency directory on Ubuntu arm64:

~~~bash
mkdir -p "$RSI_DIR/deps/volatile-ram/"{debs,root}
(
    cd "$RSI_DIR/deps/volatile-ram/debs"
    apt download nbdkit libnbd-bin libnbd0
    for package in ./*.deb; do dpkg-deb -x "$package" ../root; done
)
~~~

### Start a prepared full run

The following commands start live benchmark work. Use them only after authorization to start. The checked-in units use the checkout and run directory above.

~~~bash
mkdir -p "$HOME/.config/systemd/user"
install -m 644 scripts/experiments/webarena_full_chains/webarena-full{,-watcher}.service "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user start webarena-full.service webarena-full-watcher.service
~~~

### Reduced schedule for the forward run

The forward run switched to three fixed chain slots per task, with up to six active chains across two tasks. Each slot keeps its original source, treatment order and four sequential retries. The primary analysis uses slots 1–3 of each task (561 chains, 2,805 episodes). Earlier attempts in slots 4–10 remain available separately.

The run's private `schedule-amendment.json` records the effective time, number of validated primary slots at the transition, original manifest hash, and amended software release hash. The controller verifies both releases on launch. Chain inputs retain the original manifest identity so completed stages and frozen lessons can resume. The local watcher estimates remaining time from new completions after the transition.
