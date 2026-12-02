# Agent handoff for a reverse-order WebArena Shopping run

Run the full 187-task Shopping experiment. Visit new tasks in reverse pinned catalog order, starting with **798, 797, 796, 795** and ending with **24, 23, 22, 21**. Task IDs have gaps. Use the 187 Shopping-only entries. This is an independent run with 1,870 chains and 9,350 scored episodes.

## Prepare the scheduler

Start from the `develope-rsi` branch. Its existing controller visits new tasks in forward order. Implement and test the following change in your own checkout before provisioning or starting the reverse run.

1. Add a task-order option to full-run provisioning and record the selection in the manifest before the software release is frozen. Keep forward order as the default for existing callers and manifests. A reverse run must explicitly select reverse order. Reject an attempt to resume a run with a different order.
2. Keep `manifest["tasks"]` in its original pinned catalog order. The controller checks that list against the upstream catalog, and the chain uses its index to rotate the four retry conditions. In `run_queue`, initialize pending task states for first visits by iterating over the reversed canonical list when reverse order is selected. Keep task lookup keyed by the actual task ID.
3. Preserve the existing recovery schedule. The next **new** task always follows reverse order. A previously visited task can reappear when its blocked slots are due. Resume from verified stage receipts, retain completed slots and frozen lessons, and record blocker history while other eligible work continues.
4. Test the normal scheduler entry point using temporary fixtures. Check the entire first-visit sequence against the reversed pinned list, the forward default, resume after an interruption, and a due retry interleaved with fresh tasks. Check that the retry order for a given task ID and chain slot matches the forward experiment. Run the experiment unit tests, then record the tested revision and freeze it for the run.

## Execute the same chain protocol

Run ten independent chains concurrently for the selected task. Give each chain its own writable storefront replica and restore its verified baseline before each episode. Within each chain:

1. Run one fresh no-lesson source. Save the exact source trajectory and archive its raw-experience MemT tensor.
2. Use the existing source judge and lesson extractor with GPT-6.2-sol through the ChatGPT login. Extract and freeze one lesson set for this source. Encode those exact lesson bytes with MemT and verify both tensor archives.
3. Run the four retries sequentially in the existing rotated order. The conditions are no lessons, frozen text lessons, the tensor from those same lesson bytes, and the raw-experience tensor. Keep actor settings, browser controls, score rubrics and sampling settings consistent with the forward experiment.
4. For the source and every retry, record official hard accuracy, GPT-6.2-sol partial accuracy and binary fuzzy match, actor rounds, generated tokens and completion time. Preserve valid zero scores and explicitly unavailable hard scores with their denominators.

## Launch and verify

Use a separate compatible host for a simultaneous reverse run. The checked-in deployment shares service names, ports, locks and native publication names across runs on a host. A second output directory alone cannot isolate them. If only the forward-run host is available, wait until its workload releases those resources and use a fresh private run directory and dedicated services for the reverse run. Preserve the forward run and its reports.

Follow the [GB10 setup, verified storefront reset and full-run launch instructions](README.md). Point provisioning, both service units and the watcher's controller-status lookup at the reverse deployment. Use the new order option during preparation. Before launch, inspect the frozen manifest for reverse order, 187 tasks, ten slots per task, and all five episode roles. Start the controller and local watcher with email delivery off.

Confirm that the ten-way isolation and overlap check passes, that task 798 opens ten source slots, and that 797 is the next newly visited task. Report the run directory, frozen revision, first task, capacity result and local report paths. Monitor validated chains and blockers in `STATUS.md`, per-task means and paired denominators in `TASK-SCORES.md`, and completion in `WATCHER-FINAL.md`. The completion target is ten validated chains on each of the 187 tasks.
