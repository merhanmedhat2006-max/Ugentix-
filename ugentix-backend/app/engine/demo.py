"""DEMO engine. It produces SIMULATED results only.

It does not open a browser and never sends a request to the target URL. It exists so the whole product flow
(configure -> run -> live view -> issues -> report) works end to end before the real AI Engine is ready.
Results are deterministic for a given test_id.
"""
import random
import time
from typing import Callable
from urllib.parse import urljoin

from .base import EventSink

PATHS = ["/", "/products", "/about", "/contact", "/checkout"]

RECOMMENDATIONS = {
    "broken_link": "Fix or remove links that lead to missing pages, and add a helpful 404 page.",
    "repeated_failure": "Show clear feedback when an action fails and make sure the control responds on the first try.",
    "missing_label": "Give every form field and image a programmatic label or text alternative.",
    "keyboard_trap": "Make sure every interactive element can be reached and left with the keyboard.",
    "incomplete_goal": "Simplify the workflow and make the next step obvious at every stage.",
}

_TEMPLATES = {
    "ExplorerAgent": [
        ("navigation", "Opened a page from the main menu"),
        ("click", "Followed a link to another section"),
        ("navigation", "Visited a page not linked from the home page"),
        ("click", "Opened a feature page"),
    ],
    "GoalOrientedAgent": [
        ("navigation", "Started the configured workflow"),
        ("input", "Filled in a form field"),
        ("click", "Submitted the form"),
        ("click", "Checked the final step of the goal"),
    ],
    "FrustratedAgent": [
        ("click", "Tried an action quickly"),
        ("click", "Repeated the same action"),
        ("click", "Tried the action a third time"),
        ("navigation", "Went back and tried another route"),
    ],
    "AccessibilityAgent": [
        ("keyboard_navigation", "Moved through the page with the Tab key"),
        ("label_check", "Checked a form field for a label"),
        ("keyboard_navigation", "Reached a button with the keyboard"),
        ("label_check", "Checked an image for a text alternative"),
    ],
}


def build_url(base: str, index: int) -> str:
    return urljoin(base.rstrip("/") + "/", PATHS[index % len(PATHS)].lstrip("/"))


class DemoEngine:
    name = "demo"

    def __init__(self, step_delay: float = 0.6, sleep: Callable[[float], None] = time.sleep):
        self.step_delay = step_delay
        self._sleep = sleep

    def run(self, config: dict, sink: EventSink, should_stop: Callable[[], bool]) -> None:
        rng = random.Random(config["test_id"])
        base = config["target_url"]
        agents = [a for a in config.get("selected_agents", []) if a.get("enabled", True)]
        for a in agents:
            sink.agent_status(a["agent_id"], "waiting")

        issue_ids: dict[str, list[str]] = {}
        total, failures = 0, 0
        for a_index, agent in enumerate(agents):
            agent_id, agent_type = agent["agent_id"], agent["agent_type"]
            sink.agent_status(agent_id, "active")
            templates = _TEMPLATES[agent_type]
            for i, (action_type, text) in enumerate(templates):
                if should_stop():
                    sink.agent_status(agent_id, "stopped")
                    for rest in agents[a_index + 1:]:
                        sink.agent_status(rest["agent_id"], "stopped")
                    return
                url = build_url(base, a_index + i)
                failed = self._fails(agent_type, i, rng)
                err = {"error_code": "ELEMENT_NOT_FOUND", "message": "Target element was not found."} if failed else None
                sink.action(agent_id, action_type, text, url, "failure" if failed else "success", err)
                total += 1
                failures += int(failed)
                if failed:
                    kind, sev, desc = self._issue_for(agent_type, text)
                    iid = sink.issue(kind, desc, sev, url, agent_id)
                    issue_ids.setdefault(agent_id, []).append(iid)
                self._sleep(self.step_delay)

            ids = issue_ids.get(agent_id, [])
            sink.feedback(
                agent_id, "issue_summary" if ids else "summary",
                f"{agent_type} finished with {len(ids)} issue(s) found." if ids else f"{agent_type} completed its steps without problems.",
                ids, RECOMMENDATIONS.get(self._kind_for(agent_type)) if ids else None,
            )
            sink.agent_status(agent_id, "finished")

        sink.metric("page_load_time", round(rng.uniform(800, 2800), 1), "ms")
        sink.metric("time_to_first_byte", round(rng.uniform(80, 450), 1), "ms")
        sink.metric("total_actions", float(total), "count")
        sink.metric("success_rate", round(100 * (total - failures) / total, 1) if total else 0.0, "percent")

    # --- helpers (pure, unit-tested) ---
    @staticmethod
    def _fails(agent_type: str, step: int, rng: random.Random) -> bool:
        roll = rng.random()  # always consumed so the sequence stays stable
        if agent_type == "FrustratedAgent":
            return step in (1, 2)
        if agent_type == "AccessibilityAgent":
            return step == 1 or (step == 3 and roll < 0.5)
        if agent_type == "ExplorerAgent":
            return step == 2 and roll < 0.6
        return step == 3 and roll < 0.5  # GoalOrientedAgent

    @staticmethod
    def _kind_for(agent_type: str) -> str:
        return {"ExplorerAgent": "broken_link", "GoalOrientedAgent": "incomplete_goal",
                "FrustratedAgent": "repeated_failure", "AccessibilityAgent": "missing_label"}[agent_type]

    @classmethod
    def _issue_for(cls, agent_type: str, step_text: str) -> tuple[str, str, str]:
        kind = cls._kind_for(agent_type)
        severity = {"broken_link": "medium", "incomplete_goal": "high", "repeated_failure": "medium", "missing_label": "high"}[kind]
        description = {
            "broken_link": "A link led to a page that could not be reached.",
            "incomplete_goal": "The agent could not complete the final step of the goal.",
            "repeated_failure": "The same action failed several times in a row.",
            "missing_label": "A form field or image has no accessible label.",
        }[kind]
        return kind, severity, description
