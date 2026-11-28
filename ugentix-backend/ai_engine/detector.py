"""Journey Analyzer + Issue Detector (INTERFACES.md 1.3-E).

Turns recorded journeys (steps) and raw page checks into Detected Issues (2.5). Pure functions: easy to unit-test.
Issue types: broken_link, repeated_failure, incomplete_goal, missing_label, keyboard_trap, accessibility,
navigation, functional, usability, performance.
"""
import re
from dataclasses import dataclass

from .models import PageCheck, Step

SLOW_MS, VERY_SLOW_MS = 3000, 6000

RECOMMENDATIONS = {
    "broken_link": "Fix or remove links that lead to missing pages, and add a helpful 404 page.",
    "repeated_failure": "Show clear feedback when an action fails and make sure the control responds on the first try.",
    "missing_label": "Give every form field and image a programmatic label or text alternative.",
    "keyboard_trap": "Make sure every interactive element can be reached and left with the keyboard.",
    "incomplete_goal": "Simplify the workflow and make the next step obvious at every stage.",
    "accessibility": "Add a visible label or accessible name to the affected element and follow the WCAG basics.",
    "navigation": "Add a clearer link or a way back from this page.",
    "functional": "Check the failing request or script error and make sure valid input is accepted.",
    "usability": "Make the main action easier to find and give clear feedback after every interaction.",
    "performance": "Reduce page weight (images, scripts), enable caching and compression, and check server response time.",
}


@dataclass
class Finding:
    issue_type: str
    severity: str
    description: str
    page_url: str
    agent_id: str
    recommendation: str | None = None   # set when the LLM analysis layer rewrote this finding


def _sev_rank(s: str) -> int:
    return {"low": 0, "medium": 1, "high": 2}[s]


class IssueDetector:
    def __init__(self):
        self._seen: set[tuple] = set()

    def analyze(self, agent_id: str, steps: list[Step], checks: list[PageCheck]) -> list[Finding]:
        found = self._from_journey(agent_id, steps) + [f for c in checks for f in self._from_check(c)]
        out = []
        for f in found:
            key = (f.issue_type, f.page_url) if f.issue_type == "broken_link" else (f.issue_type, f.page_url, f.description)
            if key not in self._seen:
                self._seen.add(key)
                out.append(f)
        return sorted(out, key=lambda f: -_sev_rank(f.severity))

    # --- journey analysis ---
    @staticmethod
    def _from_journey(agent_id: str, steps: list[Step]) -> list[Finding]:
        res: list[Finding] = []
        i = 0
        while i < len(steps):
            s = steps[i]
            if s.ok or s.meta.get("covered"):
                i += 1
                continue
            # run of consecutive failures of the same action type on the same page = repeated unsuccessful action
            j = i
            while j + 1 < len(steps) and not steps[j + 1].ok and steps[j + 1].action_type == s.action_type and steps[j + 1].page_url == s.page_url:
                j += 1
            run = j - i + 1
            if s.meta.get("kind") == "goal":
                res.append(Finding("incomplete_goal", "high", f"The agent could not complete the goal: {s.meta.get('goal', s.description)}. {s.message or ''}".strip(), s.page_url, agent_id))
            elif s.error_code and s.error_code.startswith("HTTP_4") or s.error_code in ("HTTP_404", "HTTP_410"):
                res.append(Finding("broken_link", "medium" if s.error_code != "HTTP_404" else "high",
                                   f"A link led to a page that could not be reached ({s.error_code.replace('HTTP_', 'HTTP ')}). {s.meta.get('found_on', '')}".strip(), s.page_url, agent_id))
            elif s.error_code and s.error_code.startswith("HTTP_5"):
                res.append(Finding("functional", "high", f"The server returned {s.error_code.replace('HTTP_', 'HTTP ')} for this page.", s.page_url, agent_id))
            elif s.error_code in ("NAVIGATION_TIMEOUT", "NAVIGATION_FAILED"):
                res.append(Finding("broken_link", "high", f"The page could not be loaded ({s.message or s.error_code}).", s.page_url, agent_id))
            elif s.error_code == "BLOCKED_TARGET":
                pass  # a safety block, not a defect of the application
            elif run >= 2:
                res.append(Finding("repeated_failure", "medium", f"The same action failed {run} times in a row: {re.sub(r' [(]attempt [0-9]+[)]', '', s.description)}.", s.page_url, agent_id))
            elif s.action_type == "click":
                res.append(Finding("usability", "low", f"{s.description} gave no visible reaction.", s.page_url, agent_id))
            else:
                res.append(Finding("functional", "medium", f"{s.description} failed ({s.message or s.error_code}).", s.page_url, agent_id))
            i = j + 1
        return res

    # --- page checks ---
    @staticmethod
    def _from_check(c: PageCheck) -> list[Finding]:
        d, a, u = c.detail, c.agent_id, c.page_url
        k = c.kind
        F = lambda t, s, text: [Finding(t, s, text, u, a)]  # noqa: E731
        if k == "slow_page":
            ms = d["load_ms"]
            return F("performance", "high" if ms >= VERY_SLOW_MS else "medium", f"The page took {ms / 1000:.1f} s to load; users may give up waiting.")
        if k == "console_errors":
            return F("functional", "low", f"The page logged {d['count']} JavaScript console error(s), for example: {d['sample']}")
        if k == "page_errors":
            return F("functional", "medium", f"The page threw {d['count']} uncaught script error(s), for example: {d['sample']}")
        if k == "failed_requests":
            return F("functional", "medium", f"{d['count']} resource request(s) failed on this page, for example {d['sample']}.")
        if k == "dead_end":
            return F("navigation", "medium", "This page has no links, so a user has no way to continue from here.")
        if k == "empty_form_accepted":
            return F("functional", "medium", "A form accepted a submission with every required field empty.")
        if k == "poor_404":
            return F("navigation", "low", d["text"])
        if k == "unresponsive_control":
            return F("repeated_failure", "medium", f"The control {d['name']!r} did not react after {d['attempts']} clicks.")
        if k == "form_no_validation":
            return F("usability", "low", "A form has no required fields, so empty or incomplete submissions would not be stopped.")
        if k == "missing_title":
            return F("accessibility", "medium", "The page has no title, so screen readers and browser tabs cannot describe it.")
        if k == "missing_lang":
            return F("accessibility", "medium", "The page does not declare its language (html lang attribute).")
        if k == "no_h1":
            return F("accessibility", "low", "The page has no main heading (h1).")
        if k == "heading_skip":
            return F("accessibility", "low", "Heading levels are skipped (for example h1 followed by h3).")
        if k == "zoom_blocked":
            return F("accessibility", "medium", "The viewport settings block pinch zoom, which hurts low-vision users.")
        if k == "images_missing_alt":
            return F("missing_label", "high" if d["count"] > 3 else "medium", f"{d['count']} image(s) have no text alternative, for example {d['sample']}.")
        if k == "unlabeled_inputs":
            return F("missing_label", "high", f"{d['count']} form field(s) have no accessible label, for example {d['sample']}.")
        if k == "unnamed_controls":
            return F("missing_label", "high", f"{d['count']} link(s) or button(s) have no accessible name, for example {d['sample']}.")
        if k == "keyboard_trap":
            return F("keyboard_trap", "high", f"Keyboard focus got stuck on {d['element']} and could not move on with the Tab key.")
        if k == "no_focus_indicator":
            return F("accessibility", "medium", f"{d['count']} focusable element(s) show no visible focus indicator.")
        if k == "no_keyboard_focus":
            return F("accessibility", "high", "Pressing Tab never moved focus to any element, so the page cannot be used with a keyboard.")
        if k == "llm_finding":
            # A finding written by the LLM page review; the analysis layer validates type and severity.
            t = d.get("issue_type") if d.get("issue_type") in RECOMMENDATIONS else "usability"
            sev = d.get("severity") if d.get("severity") in ("low", "medium", "high") else "medium"
            return F(t, sev, d.get("text") or "The reviewing agent reported a problem on this page.")
        return []
