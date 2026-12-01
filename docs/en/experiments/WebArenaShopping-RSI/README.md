# WebArena Shopping same-task retry adaptation

The runner uses a separate source attempt, one frozen proxy judgment and up to three lessons per task. It rotates the three retry conditions across tasks. Run from the JiuwenSwarm repository root on the local Linux inference host. The browser, native model and QEMU monitor must all be local to the runner. Runtime artifacts default to a private directory under ~/Documents/WebArenaShopping-RSI.

## GB10 setup

The installed experiment Python is ~/Documents/WebArenaShopping-RSI/deps/venv/bin/python. It shares the existing MemT client and checkpoint tokenizer. Its BrowserGym and Playwright packages are isolated from the inference service.

~~~bash
cd ~/Mem-Jiuwen
export RSI_DIR="$HOME/Documents/WebArenaShopping-RSI"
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

## Full cohort on the GB10

The full-cohort controller is in `scripts/experiments/webarena_shopping_queue/`. The GB10 user service `webarena-shopping-queue.service` starts it across logouts and reboots. It waits for a verified three-task smoke run. For each smoke case it checks seven stage receipts, all four browser evaluations, the website baseline, native session isolation, exact lesson bytes and tensor identity. Every condition must have produced a browser action in the smoke sample. Missing fuzzy scores are recorded separately.

The full cohort counts the three verified smoke cases once and references their original artifacts. It runs the remaining 184 Shopping tasks in ascending ID order. The retry conditions rotate across the combined cohort. Every new task collects its own source and freezes its lessons. The five-step budget, token limits, model and score providers match the smoke run. On this emulated host, two smoke source starts timed out before inference while loading the homepage. The recovery worker allows seven minutes for initial page navigation. After setup the browser navigation timeout returns to 90 seconds. Individual BrowserGym actions keep their upstream limits, including a 500 ms locator-click timeout. The same setup allowance applies to every arm of each recovered or new task.

On this deployment, the private directory `~/Documents/WebArenaShopping-RSI/full-01/software/` contains the frozen Python modules used by the service. The signed-in Gmail transport is the existing local `~/Documents/LongMemEval/gmail_job.py`. An outbox freezes each message body. Each send checks Gmail's Sent folder for its unique tag and saves a delivery receipt. Email thresholds are 47, 94 and 141 processed tasks. Counts distinguish completed tasks, blocked tasks and missing scores. The final email includes all three paired comparisons. The service monitors the current task independently of the shell that launched it.

~~~bash
systemctl --user status webarena-shopping-queue.service webarena-shopping-rsi.service
journalctl --user -u webarena-shopping-queue.service -n 30
cat ~/Documents/WebArenaShopping-RSI/full-01/STATUS.md
ls ~/Documents/WebArenaShopping-RSI/full-01/mail
~~~

The worker reuses completed stages after verifying input and output hashes. A recoverable interrupted browser start or trajectory is moved under `interrupted/` before another attempt from the original baseline. There are at most two such retries per stage. Proxy formatting failures and ambiguous writer transactions are retained for inspection. A blocked retry allows the other retries to proceed. The controller records the reason and debug evidence for each blocked case and sends the requested notification. Global service outages trigger health checks and retries. After a process interruption, start the existing service with `systemctl --user start webarena-shopping-queue.service`. Each run's `summary.csv`, `summary.json`, and `REPORT.md` contain measured results.

## Ten-repeat no-lesson diagnostic

The repeatability runner exercises the selected Shopping task ten times. It inherits the cohort actor temperature (0.7 on the GB10) unless an override is passed. The first diagnostic on task 26 explicitly used 0.0 to test greedy decoding. Default-temperature series use separate directories. Each trial uses a fresh authenticated browser, the verified Magento snapshot, an empty read-only MemT session, requested seed 42, and the original five-step and 256-token budgets.

At the start of each trial the browser refreshes the storefront's customer and cart sections using Magento's own read endpoint. Browser observations wait for those sections, completed page load, and idle Magento AJAX. On a product page it also checks that the product information exists and that a visible review section with a review link has loaded its content. It then requires three successive matching URL and accessibility-tree observations, sampled at least 500 ms apart. Visible elements are assigned labels using their tree ancestry, role, name and sibling occurrence. Before executing an action, only arguments designating an element are translated back to the live BrowserGym IDs. Each trial saves the mapping and the actual commands. The first model-visible token sequence is frozen and checked before the first inference in subsequent trials. A failed check is recorded as an incomplete repeat. The repetitions still report differences that arise later in a trajectory.

With the cohort queue stopped and the dedicated Magento and MemT services available, the command below runs the diagnostic. A new directory under the experiment root selects a new series. Completed trial receipts are verified when resuming the same series.

~~~bash
cd ~/Mem-Jiuwen
source ~/Documents/WebArenaShopping-RSI/deps/venv/bin/activate
export PYTHONPATH=.
python -m scripts.experiments.webarena_shopping_rsi.repeatability \
    "$HOME/Documents/WebArenaShopping-RSI/repeat-26-default" --task 26
python -m scripts.experiments.webarena_shopping_rsi.repeatability \
    "$HOME/Documents/WebArenaShopping-RSI/repeat-274-default" --task 274
~~~

The output directory contains the per-repeat trajectories, readiness checks, ID mappings, exact token inputs and outputs, official scores, and native-memory audits. REPORT.md and summary.json give the score distribution and the first point at which any observation, input, output or action sequence diverged.

## Parallel retry study for tasks 24 and 274

The parallel controller runs one fresh source attempt for each task and repeat. It freezes that source's judgment, lessons and tensor before launching three browser processes against three independently writable copies of the verified QEMU snapshot. Each browser uses its own MemT session. The actor temperature is 0.7. The source requests seed 41 and the three retries request seed 42. Physical replica assignments rotate each repeat. Chromium sees the same storefront origin in every condition. A local proxy identifies the replica that served each browser's authenticated first page. A barrier synchronizes the first inference requests after all three browsers have verified their normalized starting tokens.

The GB10 study directory is `~/Documents/WebArenaShopping-RSI/parallel-chains-24-274/`. Its `isolation.json` records a one-replica database mutation, independence of the other two replicas and rollback. `guests/disk-hashes.txt` records checksums taken with the original guest stopped. Each replica has its own writable disk, QMP socket and baseline receipt. The original storefront port stays unbound during the study to detect unintended direct connections. Keep the machine's model memory guard enabled.

With all three verified replicas running, start or resume the controller from the repository root using the experiment virtual environment. The controller resumes completed stages by their input and output checksums. Verify any interrupted stage before resuming it.

~~~bash
python -m scripts.experiments.webarena_parallel_chains "$RSI_DIR/parallel-chains-24-274"
~~~

`REPORT.md` lists the official scores per chain and condition. `summary.json` includes paired score differences, source and no-lesson agreement, and overlap between the retries' native inference requests. Overlap measures wall-clock time with requests in flight. Failed or unavailable evaluations have no numeric reward. Files under `task-*/chain-*/` identify the actor and contain the reset, routing, scoring, native-memory and lesson-byte receipts.

## GPT fuzzy scoring of saved answers

For a Shopping task using WebArena's unachievable-reason fuzzy rule, run the command below with a ChatGPT-authenticated Codex CLI. It reads completed episode receipts and reconstructs the answer passed to the official evaluator. BrowserGym supplies `whatever` when the final chat message is from the user. The scorer sends the task, reference reason and distinct normalized answers in a single blinded batch. It caches validated judgments and writes a separate score table under the experiment run. Task 274 keeps its deterministic URL score.

~~~bash
python -m scripts.experiments.webarena_parallel_chains.gpt_fuzzy \
    "$RSI_DIR/parallel-chains-24-274" "$RSI_DIR/deps/reasoning-bank/third_party/webarena/test.raw.json" --task 24
~~~

## Stronger extractor and a raw-experience memory archive

Task 189 asks for the total cost of the latest pending order. Of the 89 processed tasks in the overnight cohort, 63 had four numeric scores in completed cases. Task 189 scored 0 on both the source and empty retry, and 1 with each representation. It uses a local string evaluator. This outcome-informed selection identifies a case with demonstrated headroom. One historical chain does not estimate typical performance.

The extractor uses the existing successful/failed source prompts, observable evidence, frozen MemT judgment, lesson validation and single format repair. Only its model call goes to GPT-6.2 Sol via the existing ChatGPT Codex login. The CLI controls GPT sampling and generation length. Its receipt logs the requested native settings separately from actual usage. The actor and judge remain local MemT sessions. The primary comparison is the mean within-repeat difference between tensor and text retry scores.

Every chain writes the following two artifacts using independent native writer and restore-verifier sessions.

- `raw_experience/experience.safetensors` encodes the exact UTF-8 contents of the source's `trajectory.jsonl`, including observations, actions and browser errors. Its encoding receipt identifies the source document and the archived tensor by SHA-256.
- `encoding/lesson.safetensors` encodes the canonical `extractor/lessons.txt`. Only this archive initializes the tensor retry. The text retry receives the same bytes in its system prompt. The no-lesson and text sessions start with empty native state.

On the provisioned GB10, run from the repository root. This entry point locks the dedicated storefront, reuses the verified replica disks, runs the three retries concurrently, verifies the receipts and restores the original storefront. The final argument is the number of fresh chains. Use a separate run ID for each protocol or repeat-count change.

~~~bash
bash scripts/experiments/webarena_parallel_chains/run-gb10.sh gpt189-study 189 10
~~~

The experiment directory contains per-chain results, `summary.json` with paired differences, and `verification.json` with tensor identities and request overlap. Local tensors and browser traces stay in the private experiment directory.
