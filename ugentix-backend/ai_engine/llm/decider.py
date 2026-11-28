"""LLM step decider: turns one model reply into a validated, safety-checked next action.

The model proposes; this layer disposes. Everything the model returns is untrusted input: the action name must be
known, the element id must exist on the page the model was shown, risky controls and credential/payment fields are
refused, and navigation must stay on the target site.
"""
from dataclasses import dataclass

from ..browser import same_origin
from .client import LLMClient, LLMError
from .prompts import decide_messages

ACTIONS = {"click", "fill", "scroll", "back", "goto", "tab", "finish"}
FILLABLE = {"text", "email", "tel", "url", "number", "search", "textarea", "select", "date", "checkbox", "radio"}


@dataclass
class Decision:
    action: str
    target: int | None = None
    value: str | None = None
    url: str | None = None
    success: bool | None = None
    reason: str = ""
    thought: str = ""
    blocked: str | None = None      # why the safety layer refused the proposal (the action is not executed)


class LLMDecider:
    def __init__(self, client: LLMClient, agent_type: str, persona: dict, base_url: str,
                 allow_risky: bool = False, allow_form_submit: bool = False):
        self.client, self.agent_type, self.persona, self.base_url = client, agent_type, persona, base_url
        self.allow_risky, self.allow_form_submit = allow_risky, allow_form_submit

    def decide(self, objective: str, state: dict) -> Decision | None:
        """None means "no LLM answer" (not configured, failed, or budget spent): the caller falls back to rules."""
        if not self.client.ready:
            return None
        payload = {**state, "objective": objective,
                   "safety": {"risky_actions_allowed": self.allow_risky, "form_submit_allowed": self.allow_form_submit,
                              "credentials_allowed": False}}
        try:
            data = self.client.complete_json(*decide_messages(self.agent_type, self.persona, payload))
        except LLMError:
            return None
        return self.validate(data, state.get("elements") or [])

    def validate(self, data: dict, elements: list[dict]) -> Decision:
        action = str(data.get("action") or "").strip().lower()
        thought = str(data.get("thought") or "")[:200].replace("\n", " ")
        if action not in ACTIONS:
            return Decision("finish", success=False, thought=thought,
                            reason=f"The model proposed an unknown action ({action or 'none'}), so the agent stopped.")
        if action == "finish":
            return Decision("finish", success=bool(data.get("success", True)), thought=thought,
                            reason=str(data.get("reason") or "")[:200])
        if action == "goto":
            url = str(data.get("url") or "").strip()
            if not url.startswith(("http://", "https://")) or not same_origin(url, self.base_url):
                return Decision("goto", url=url, thought=thought,
                                blocked="the model wanted to leave the site under test")
            return Decision("goto", url=url, thought=thought)
        if action in ("click", "fill"):
            try:
                tid = int(data.get("target"))
            except (TypeError, ValueError):
                return Decision(action, thought=thought, blocked="the model did not name a valid element")
            el = next((e for e in elements if e.get("id") == tid), None)
            if el is None:
                return Decision(action, target=tid, thought=thought,
                                blocked="the model named an element that is not on the page")
            if action == "click" and el.get("risky") and not self.allow_risky:
                return Decision(action, target=tid, thought=thought,
                                blocked="risky controls (buy, pay, delete, log out...) are not clicked by default")
            if action == "fill":
                if el.get("sensitive"):
                    return Decision(action, target=tid, thought=thought,
                                    blocked="password, card and OTP fields are never filled")
                if el.get("kind") != "input" or (el.get("type") or "") not in FILLABLE:
                    return Decision(action, target=tid, thought=thought,
                                    blocked="that element is not a fillable field")
                value = str(data.get("value") or "")[:120].replace("\n", " ").strip()
                if not value:
                    return Decision(action, target=tid, thought=thought, blocked="the model gave no value to type")
                return Decision(action, target=tid, value=value, thought=thought)
            return Decision("click", target=tid, thought=thought)
        return Decision(action, thought=thought)
