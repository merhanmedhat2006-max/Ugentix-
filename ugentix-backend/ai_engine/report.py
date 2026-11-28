"""Report Generator (INTERFACES.md 1.3-G): combines results, issues, metrics and feedback into a Testing Report (2.8)."""
from datetime import datetime, timezone

from .detector import RECOMMENDATIONS

WEIGHT = {"high": 8, "medium": 4, "low": 1}


def health_score(issues: list[dict]) -> int:
    return max(0, 100 - sum(WEIGHT[i["severity"]] for i in issues))


def build_report(test_id: str, status: str, issues: list[dict], metrics: list[dict], feedback: list[dict],
                 steps_by_agent: dict[str, list], pages: list[str], notes: list[str], ai: dict | None = None) -> dict:
    by_sev = {s: sum(1 for i in issues if i["severity"] == s) for s in ("high", "medium", "low")}
    by_type: dict[str, int] = {}
    for i in issues:
        by_type[i["issue_type"]] = by_type.get(i["issue_type"], 0) + 1
    recs = [{"issue_type": t, "text": RECOMMENDATIONS[t], "issue_count": n} for t, n in sorted(by_type.items(), key=lambda x: -x[1]) if t in RECOMMENDATIONS]
    return {
        "report_id": f"report_{test_id}", "test_id": test_id, "simulation_status": status,
        "detected_issues": issues, "performance_metrics": metrics, "agent_feedback": feedback,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {
            "health_score": health_score(issues), "issues_by_severity": by_sev, "issues_by_type": by_type,
            "pages_visited": len(pages), "pages": pages,
            "actions_by_agent": {a: {"total": len(s), "failed": sum(1 for x in s if not x.ok)} for a, s in steps_by_agent.items()},
            "recommendations": recs, "notes": notes,
            # Written by the LLM layer when a model is configured: mode/model, executive summary, priorities.
            **(ai or {}),
        },
    }
