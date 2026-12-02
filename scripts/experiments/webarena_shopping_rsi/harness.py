"""Adapter for the pinned Google ReasoningBank legacy GenericAgent (Apache-2.0).

Uses its real preprocessor, MainPrompt, action parser and BrowserGym action mapping.
Only the provider, token budgeting, repair loop and artifact sink are replaced.
"""
import os
import logging
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from .artifacts import PIN, append, digest, identity, system_text, write


def runtime(rb: Path, overlay: Path, url: str, *, record_dom_evidence: bool = False):
    if subprocess.check_output(["git", "-C", rb, "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise ValueError("Unexpected ReasoningBank revision")
    subprocess.run(["git", "-C", rb, "diff", "--quiet", "HEAD", "--", "WebArena", "third_party/webarena"], check=True)
    # Materialize the pinned trees so upstream files and installed packages remain intact.
    shutil.copytree(rb / "WebArena/agents", overlay / "agents")
    shutil.copytree(rb / "third_party/webarena", overlay / "webarena")
    (overlay / "webarena/__init__.py").touch()
    agent = overlay / "agents/legacy/agent.py"
    replace(agent, "from .utils.chat_api import ChatModelArgs", "ChatModelArgs = object")
    if record_dom_evidence:
        evaluator = overlay / "webarena/evaluation_harness/evaluators.py"
        source = evaluator.read_text()
        if source.count("selected_element[:500]") != 2:
            raise ValueError("Unexpected pinned DOM logging format")
        evaluator.write_text(source.replace("selected_element[:500]", 'snippet(selected_element, target["required_contents"])')
                             + "\nfrom scripts.experiments.webarena_full_chains.scoring import snippet\n")
    helper = overlay / "webarena/evaluation_harness/helper_functions.py"
    replace(helper, "client = genai.Client(http_options=HttpOptions(api_version=\"v1\"))",
            "from scripts.experiments.webarena_shopping_rsi.harness import offline_evaluator as client")
    sys.path[:0] = [str(overlay), str(rb / "WebArena")]
    for key in ("SHOPPING", "SHOPPING_ADMIN", "REDDIT", "GITLAB", "WIKIPEDIA", "MAP", "HOMEPAGE"):
        endpoint = url if key == "SHOPPING" else f"http://{key.lower().replace('_', '-')}.invalid"
        os.environ[key] = os.environ["WA_" + key] = endpoint
    from agents.legacy import dynamic_prompting
    from agents.legacy.agent import GenericAgent
    from browsergym.core.env import BrowserEnv
    from browsergym.webarena.task import GenericWebArenaTask
    from webarena.evaluation_harness import evaluators

    for module, rel in ((evaluators, "webarena/evaluation_harness/evaluators.py"),
                        (dynamic_prompting, "agents/legacy/dynamic_prompting.py")):
        if Path(module.__file__).resolve() != (overlay / rel).resolve():
            raise ValueError("Unexpected harness/evaluator import path")

    class ShoppingTask(GenericWebArenaTask):
        def validate(self, page, chat_messages):
            try:
                result = super().validate(page, chat_messages)
            except EvaluatorUnavailable:
                self.official = {"reward": None, "status": "unavailable", "provider": "gemini-2.5-pro",
                                 "reason": "Pinned fuzzy evaluator requires a paid provider"}
                done = bool(chat_messages and chat_messages[-1]["role"] in ("assistant", "infeasible"))
                return 0.0, done, "", {}
            self.official = {"reward": float(result[0]), "status": "evaluated", "provider": "deterministic"}
            return result

    return SimpleNamespace(dp=dynamic_prompting, agent=GenericAgent, env=BrowserEnv, task=ShoppingTask,
                           evaluator=str(evaluators.__file__), evaluator_sha256=digest(Path(evaluators.__file__)))


class EvaluatorUnavailable(RuntimeError):
    pass


class OfflineEvaluator:
    @property
    def models(self):
        raise EvaluatorUnavailable("Paid fuzzy evaluation is disabled")


offline_evaluator = OfflineEvaluator()


def replace(path: Path, old: str, new: str) -> None:
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Upstream patch context changed: {path.name}")
    path.write_text(source.replace(old, new))


def visible(obs: dict) -> dict:
    return {k: obs[k] for k in ("axtree_txt", "last_action_error", "url", "chat_messages", "goal")}


def final_response(obs: dict) -> str:
    return next((m["message"] for m in reversed(obs["chat_messages"]) if m["role"] == "assistant"), "")


def episode(harness, model, session, folder: Path, task: dict, arm: str, lessons: str | None,
            seed: int, args, expected_start: dict | None = None, control=None, started_clock: float | None = None) -> None:
    dp = harness.dp
    flags = dp.Flags(use_html=False, use_ax_tree=True, use_screenshot=False, use_thinking=False,
                     use_error_logs=True, use_past_error_logs=True, use_action_history=True, use_history=True,
                     multi_actions=True, use_abstract_example=True, enable_chat=True, demo_mode="default")
    agent = harness.agent(SimpleNamespace(make_chat_model=lambda: None), flags)
    base = dp.SystemPrompt().prompt + "\nRespond in English."
    system = system_text(base, arm, lessons)
    mapping = agent.action_set.to_python_code
    if control is not None:
        mapping = control.action_mapping(mapping)
    env = harness.env(harness.task, task_kwargs={"task_id": task["task_id"]}, headless=True, timeout=90000,
                      viewport={"width": 1500, "height": 1280}, slow_mo=30,
                      action_mapping=mapping)
    traj = folder / "trajectory.jsonl"
    steps = repairs = actions = errors = 0
    reason = "step_limit"
    logger = logging.getLogger("webarena.eval_log")
    handler = logging.FileHandler(folder / "official_trace.jsonl", encoding="utf-8")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(handler)
    try:
        raw, _ = env.reset(seed=0)
        obs = agent.obs_preprocessor(raw) if control is None else control.observe(env, agent)
        if obs["goal"] != task["intent"]:
            raise ValueError("Browser task intent differs from frozen catalog")
        info = env.page.evaluate("""async url => {
            const response = await fetch(url, {cache: "no-store", signal: AbortSignal.timeout(90000)});
            return response.ok ? (await response.json()).customer || {} : {};
        }""", os.environ["SHOPPING"] + "/customer/section/load/?sections=customer")
        if not info.get("firstname"):
            raise ValueError("Browser login did not produce an authenticated Magento customer")
        initial = {"url": obs["url"], "title": env.page.title(), "account_name_hash": identity(info["firstname"]),
                   "tree_hash": identity(obs["axtree_txt"])}
        write(folder / "browser_start.json", initial)
        if expected_start and any(initial[k] != expected_start[k] for k in ("url", "title", "account_name_hash")):
            raise ValueError("Browser start URL, title or authenticated customer differs from the source")
        append(traj, {"observation": visible(obs)})
        for step in range(args.steps):
            agent.obs_history.append(obs)
            prompt = dp.MainPrompt(agent.obs_history, agent.actions, agent.memories, agent.thoughts, flags)
            # Reserve a fixed token allowance for lessons and repair history in every arm.
            limit = model.limit(args.actor_tokens)
            for shrink in range(25):
                messages = [{"role": "system", "content": system_text(base, "no_lessons", None)},
                            {"role": "user", "content": prompt.prompt}]
                if len(model.tokens(messages)) <= limit - args.lesson_reserve - 2*(args.actor_tokens+256):
                    break
                prompt.shrink()
            else:
                raise ValueError("Common task history budget exceeded")
            messages[0]["content"] = system
            if len(model.tokens(messages)) > limit - 2*(args.actor_tokens+256):
                raise ValueError("Lesson bundle exceeds reserved context")
            if control is not None and step == 0:
                control.check_start(model.tokens([dict(messages[0], content=system_text(base, "no_lessons", None)),
                                                  *messages[1:]]))
            parsed = None
            for attempt in range(3):
                answer = model.query(session, messages, args.actor_tokens, args.temperature, seed,
                                     folder / "requests.jsonl")
                try:
                    parsed = prompt._parse_answer(answer)
                except dp.ParseError as exc:
                    errors += 1
                    append(traj, {"step": step, "raw_action": answer, "parse_error": str(exc), "shrink": shrink})
                    if attempt < 2:
                        repairs += 1
                        messages.extend([{"role": "assistant", "content": answer},
                                         {"role": "user", "content": str(exc)[:512]}])
                    continue
                break
            if parsed is None:
                reason = "parser_exhausted"
                break
            action = parsed["action"]
            agent.actions.append(action)
            agent.memories.append(None)
            agent.thoughts.append(parsed.get("think"))
            from browsergym.core.action.parsers import highlevel_action_parser
            count = sum(map(len, highlevel_action_parser.search_string(action).as_list()))
            append(traj, {"step": step, "raw_action": answer, "action": action, "shrink": shrink,
                          "action_count": count})
            raw, _, done, truncated, _ = env.step(action)
            steps += 1
            actions += count
            obs = agent.obs_preprocessor(raw) if control is None else control.observe(env, agent)
            append(traj, {"observation": visible(obs)})
            if done or truncated:
                reason = "terminated" if done else "step_limit"
                break
        # Re-evaluate here for a parser/step limit, while the final page and DB still exist.
        env.task.validate(env.page, env.chat.messages)
        write(folder / "official_evaluation.json", env.task.official)
        timing = {"completion_seconds": time.monotonic()-started_clock} if started_clock is not None else {}
        write(folder / "result.json", {**timing, "termination": reason, "response": final_response(obs),
                                       "steps": steps, "browser_actions": actions, "parser_errors": errors,
                                       "parser_repairs": repairs, "session": session.id})
    finally:
        try:
            env.close()
        finally:
            logger.removeHandler(handler)
            handler.close()
