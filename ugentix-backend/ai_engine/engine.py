"""RealEngine: the AI Engine (INTERFACES.md 1.3-B). Implements the backend's SimulationEngine contract.

When an LLM is configured (GEMINI_API_KEY in .env, Gemini 2.5 Flash by default) the four agents decide every step
from what they see, and the issue analysis, agent feedback and report narrative are written by the model. Without a
key the same engine runs its rule-based paths, so the package works out of the box and tests need no key.
"""
import logging
import os
import time
from typing import Callable

from .agents import AGENT_CLASSES
from .agents.base import AgentContext
from .browser import BrowserSession
from .detector import IssueDetector
from .feedback import agent_feedback
from .llm.analysis import LLMAnalyzer
from .llm.client import LLMClient, LLMConfig
from .llm.prompts import persona_for
from .performance import PerformanceMonitor
from .report import build_report
from .security import UnsafeTarget, check_url
from .tracker import JourneyTracker

log = logging.getLogger("ugentix.engine")
DEFAULT_SETTINGS = {"max_steps": 300, "timeout_seconds": 300, "max_pages": 8, "step_delay_ms": 250, "submit_forms": False, "nav_timeout_ms": 15000, "max_tabs": 25}


LIMITS = {"max_steps": (10, 1000), "timeout_seconds": (30, 900), "max_pages": (1, 20), "step_delay_ms": (0, 3000), "nav_timeout_ms": (2000, 60000), "max_tabs": (5, 60), "max_retries": (1, 5), "max_targets": (1, 6)}


def sanitize_settings(raw: dict) -> dict:
    """User-supplied numbers are clamped; wrong types fall back to the defaults (never trust the request body)."""
    out = dict(raw)
    for key, (lo, hi) in LIMITS.items():
        if key in out:
            v = out[key]
            out[key] = max(lo, min(hi, int(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else DEFAULT_SETTINGS.get(key, lo)
    out["submit_forms"] = out.get("submit_forms") is True
    return out


class RealEngine:
    name = "real"

    def __init__(self, allow_private: bool | None = None, headless: bool = True, llm_config: LLMConfig | None = None):
        self.allow_private = allow_private if allow_private is not None else os.environ.get("ALLOW_PRIVATE_TARGETS", "").lower() in ("1", "true", "yes")
        self.headless = headless
        self.llm_config = llm_config

    def run(self, config: dict, sink, should_stop: Callable[[], bool]) -> None:
        agents_cfg = [a for a in config.get("selected_agents", []) if a.get("enabled", True)]
        for a in agents_cfg:
            sink.agent_status(a["agent_id"], "waiting")
        target = config["target_url"]
        check_url(target, self.allow_private)  # raises UnsafeTarget -> backend marks the simulation as failed
        settings = sanitize_settings({**DEFAULT_SETTINGS, **(config.get("simulation_settings") or {})})
        llm = LLMClient(self.llm_config or LLMConfig.from_env())
        if llm.cfg.mode == "require" and not llm.cfg.ready:
            raise RuntimeError(f"LLM_MODE=require but no model is configured. {llm.cfg.reason()}")
        analyzer = LLMAnalyzer(llm)
        goals = config.get("testing_goals") or []
        goal_plan = analyzer.plan_goals(goals) if llm.ready else {}
        tracker, perf, detector = JourneyTracker(sink), PerformanceMonitor(), IssueDetector()
        started, user_stop = time.monotonic(), should_stop
        limits = {"hit": None}

        def should_stop() -> bool:  # noqa: F811  (user stop OR a safety limit)
            if user_stop():
                return True
            if len(tracker.steps) >= settings["max_steps"]:
                limits["hit"] = f"the limit of {settings['max_steps']} steps"
            elif time.monotonic() - started > settings["timeout_seconds"]:
                limits["hit"] = f"the time limit of {settings['timeout_seconds']} seconds"
            return limits["hit"] is not None

        notes: list[str] = []
        if llm.cfg.ready:
            notes.append(f"LLM-driven run: {llm.cfg.provider}/{llm.cfg.model} chose each agent's next step, and the issue "
                         f"analysis, feedback and report text were written by the model. Page measurements (load time, "
                         f"HTTP status, console errors, labels) are collected deterministically; the model interprets them.")
        else:
            notes.append(f"Rule-based run: {llm.cfg.reason()}")
        notes.append("Results show what automated virtual users could detect; they do not replace manual testing.")

        all_issues: list[dict] = []
        all_feedback: list[dict] = []
        with BrowserSession(self.allow_private, int(settings["nav_timeout_ms"]), self.headless) as browser:
            for idx, a in enumerate(agents_cfg):
                agent_id, agent_type = a["agent_id"], a["agent_type"]
                if should_stop():
                    for rest in agents_cfg[idx:]:
                        sink.agent_status(rest["agent_id"], "stopped")
                    break
                sink.agent_status(agent_id, "active")
                persona = persona_for(agent_type, a.get("agent_settings"))
                ctx = AgentContext(browser, tracker, perf, target, goals, settings, should_stop,
                                   llm=llm, analyzer=analyzer, goal_plan=goal_plan, persona=persona)
                ctx.visited_pages = []
                agent = AGENT_CLASSES[agent_type](agent_id, ctx, a.get("agent_settings"))
                try:
                    agent.run()
                except Exception as e:  # one agent crashing must not kill the whole simulation
                    log.exception("Agent %s crashed", agent_id)
                    tracker.record(agent_id, "agent_error", f"{agent_type} stopped unexpectedly", target, False, "AGENT_CRASHED", str(e)[:200])
                    notes.append(f"{agent_type} stopped early because of an internal error: {str(e)[:120]}")
                steps = tracker.for_agent(agent_id)
                findings = detector.analyze(agent_id, steps, ctx.checks)
                if findings and analyzer.ready:
                    enriched = analyzer.enrich_findings(findings, target)
                    if enriched:
                        findings = enriched
                pairs = []
                for f in findings:
                    iid = sink.issue(f.issue_type, f.description, f.severity, f.page_url, f.agent_id)
                    pairs.append((iid, f))
                    all_issues.append({"issue_id": iid, "issue_type": f.issue_type, "description": f.description, "severity": f.severity,
                                       "page_url": f.page_url, "related_agent": f.agent_id})
                feedback_items = agent_feedback(agent_type, steps, pairs, len(ctx.visited_pages))
                if feedback_items and analyzer.ready:
                    stats = {"steps": len(steps), "ok": sum(1 for s in steps if s.ok), "pages": len(ctx.visited_pages),
                             "issues": len(findings)}
                    findings_payload = [{"issue_type": f.issue_type, "severity": f.severity, "description": f.description}
                                        for _, f in pairs]
                    rewritten = analyzer.rewrite_feedback(agent_type, persona, stats, findings_payload, feedback_items)
                    if rewritten:
                        feedback_items = rewritten
                for ftype, text, ids, rec in feedback_items:
                    sink.feedback(agent_id, ftype, text, ids, rec)
                    all_feedback.append({"agent_id": agent_id, "feedback_type": ftype, "feedback_description": text})
                sink.agent_status(agent_id, "stopped" if user_stop() else "finished")
                if should_stop():
                    for rest in agents_cfg[idx + 1:]:
                        sink.agent_status(rest["agent_id"], "stopped")
                    break
                browser.page.goto("about:blank")  # clean slate for the next agent
        if limits["hit"] and not user_stop():
            notes.append(f"The simulation stopped early because it reached {limits['hit']}. Raise max_steps / timeout_seconds in the simulation settings to explore more.")
        if llm.failures:
            notes.append(f"{llm.failures} model call(s) failed (rate limit, quota or network); those steps fell back to the "
                         f"rule-based path. {llm.describe()['reason']}")
        if llm.budget_exhausted:
            notes.append(f"The LLM call budget ({llm.cfg.max_calls} calls) ran out, so the rest of the run used rule-based decisions. Raise LLM_MAX_CALLS to allow more.")
        metrics = perf.metrics(tracker.steps)
        for name, value, unit in metrics:
            sink.metric(name, value, unit)
        pages = sorted({p["url"] for p in perf.pages})
        ai: dict = {"llm": llm.describe()}
        if analyzer.ready and all_issues:
            written = analyzer.write_report({
                "site": target,
                "counts": {"issues": len(all_issues), "high": sum(1 for i in all_issues if i["severity"] == "high"),
                           "pages": len(pages), "steps": len(tracker.steps)},
                "issues": [{k: i[k] for k in ("issue_id", "issue_type", "severity", "description", "page_url")} for i in all_issues[:25]],
                "metrics": [{"name": n, "value": v, "unit": u} for n, v, u in metrics[:10]],
                "agents": [{"agent_id": a["agent_id"], "agent_type": a["agent_type"],
                            "steps": len(tracker.for_agent(a["agent_id"])),
                            "failed": sum(1 for s in tracker.for_agent(a["agent_id"]) if not s.ok)} for a in agents_cfg],
            })
            if written:
                written_notes = written.pop("notes", [])
                ai.update(written)
                notes = notes + [n for n in written_notes if n not in notes]
        report = build_report(config["test_id"], "failed" if user_stop() else "completed", all_issues,
                              [{"metric_name": n, "metric_value": v, "unit": u} for n, v, u in metrics], all_feedback,
                              {a["agent_id"]: tracker.for_agent(a["agent_id"]) for a in agents_cfg}, pages, notes, ai=ai)
        if hasattr(sink, "report"):
            sink.report(report["summary"])
