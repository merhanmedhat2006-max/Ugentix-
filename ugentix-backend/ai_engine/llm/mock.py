"""Deterministic mock provider: no network, no key. Used by the test suite and by LLM_PROVIDER=mock.

It answers the same JSON contracts as a real model, using simple rules over the structured payload, so the whole
LLM path (agent decisions, page review, analysis, feedback, report) can be exercised end to end in CI.
"""
import json

STOPWORDS = {"the", "a", "an", "to", "of", "for", "on", "and", "my", "me", "find", "locate", "open", "go", "visit",
             "page", "that", "is", "it", "with", "in", "at", "try", "check"}


def _decide(req: dict) -> dict:
    agent = req.get("agent", "")
    elements = req.get("elements") or []
    step = int(req.get("step") or 0)
    visited = set(req.get("visited_pages") or [])
    goal = (req.get("goal") or "").lower()
    kws = [k.lower() for k in (req.get("goal_keywords") or [])] or [w for w in goal.split() if w not in STOPWORDS and len(w) > 3]
    controls = [e for e in elements if e.get("kind") in ("link", "button") and not e.get("disabled")]
    if agent == "FrustratedAgent":
        if step >= 4 or not controls:
            return {"action": "finish", "success": False, "reason": "This site is wasting my time, I am leaving.",
                    "thought": "Nothing here responds properly."}
        return {"action": "click", "target": controls[0]["id"], "thought": "Clicking the first thing I see."}
    if agent == "AccessibilityAgent":
        return {"action": "tab", "thought": "Checking where the keyboard focus lands."}
    if agent == "GoalOrientedAgent":
        for e in elements:
            hay = f"{e.get('text', '')} {e.get('href', '')}".lower()
            if any(k in hay for k in kws):
                return {"action": "click", "target": e["id"], "thought": "That looks like the page my goal needs."}
        return {"action": "finish", "success": False, "reason": "I could not find anything related to my goal.",
                "thought": "No link matches what I need."}
    for e in elements:
        if e.get("kind") == "link" and e.get("href") and e["href"] not in visited and not e.get("risky"):
            return {"action": "click", "target": e["id"], "thought": "A page I have not seen yet."}
    for e in controls:
        if not e.get("risky"):
            return {"action": "click", "target": e["id"], "thought": "Trying the remaining control."}
    return {"action": "finish", "success": True, "reason": "No unseen pages left.", "thought": "Nothing left to explore."}


def _page_review(req: dict) -> dict:
    page = req.get("page") or {}
    findings = []
    if page.get("unnamed_controls"):
        findings.append({"issue_type": "missing_label", "severity": "high",
                         "text": "Links or buttons on this page have no accessible name, so a screen-reader user cannot tell what they do."})
    elif page.get("images_missing_alt"):
        findings.append({"issue_type": "missing_label", "severity": "medium",
                         "text": "Some images have no text alternative, so their content is lost for screen-reader users."})
    return {"findings": findings[:4]}


def _analyze(req: dict) -> dict:
    out = []
    for it in req.get("issues") or []:
        desc = str(it.get("description") or "")
        sev = it.get("severity") or "medium"
        if "could not" in desc.lower() or "did not" in desc.lower():
            sev = "high"
        out.append({"index": it.get("index"), "severity": sev,
                    "description": f"AI review: {desc}"[:400],
                    "recommendation": f"Fix the {it.get('issue_type', 'reported')} problem on {it.get('page_url', 'this page')}."})
    return {"issues": out}


def _feedback(req: dict) -> dict:
    msgs = []
    for m in req.get("messages") or []:
        msgs.append({"index": m.get("index"), "text": f"AI: {str(m.get('text') or '')}"[:400]})
    return {"messages": msgs}


def _report(req: dict) -> dict:
    issues = req.get("issues") or []
    counts = req.get("counts") or {}
    site = req.get("site") or "the site"
    top = [{"issue_id": i.get("issue_id"), "title": i.get("issue_type", "issue"),
            "why": str(i.get("description", ""))[:160], "fix": f"Fix the {i.get('issue_type', 'reported')} problem."}
           for i in issues[:3] if i.get("issue_id")]
    return {
        "executive_summary": (f"AI report for {site}: {counts.get('issues', len(issues))} issue(s) found, "
                              f"{counts.get('high', 0)} of high severity, across {counts.get('pages', 0)} page(s)."),
        "site_overview": f"The visited pages suggest this is {site}.",
        "top_priorities": top,
        "notes": ["Mock LLM used: these texts come from the deterministic test provider, not from a real model."],
    }


def _goals(req: dict) -> dict:
    out = []
    for g in req.get("goals") or []:
        words = [w.strip(".,!?").lower() for w in str(g).split()]
        out.append({"goal": g, "intent": f"Reach: {g}",
                    "keywords": [w for w in words if w not in STOPWORDS and len(w) > 2][:6]})
    return {"goals": out}


def mock_complete(system: str, user: str) -> tuple[str, dict]:
    try:
        req = json.loads(user)
    except (ValueError, TypeError):
        req = {}
    task = req.get("task", "")
    handler = {"decide": _decide, "page_review": _page_review, "analyze_issues": _analyze,
               "agent_feedback": _feedback, "report_summary": _report, "goal_plan": _goals}.get(task)
    return json.dumps(handler(req) if handler else {}), {}
