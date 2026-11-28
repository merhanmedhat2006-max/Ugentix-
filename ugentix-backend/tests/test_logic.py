"""Framework-free tests: run with `python -m unittest` or pytest."""
import random
import unittest
from datetime import datetime

from app.engine.demo import DemoEngine, build_url
from app.security import (create_access_token, decode_access_token, hash_password, hash_reset_token,
                          new_reset_token, verify_password)
from app.services import stats


class RecordingSink:
    def __init__(self):
        self.statuses, self.actions, self.issues, self.metrics, self.feedbacks = {}, [], [], [], []

    def agent_status(self, agent_id, status): self.statuses[agent_id] = status

    def action(self, agent_id, action_type, description, page_url, result, error_info=None):
        self.actions.append((agent_id, action_type, page_url, result, error_info))

    def issue(self, issue_type, description, severity, page_url, related_agent):
        self.issues.append((issue_type, severity, related_agent))
        return f"issue_{len(self.issues)}"

    def metric(self, name, value, unit): self.metrics.append((name, value, unit))

    def feedback(self, agent_id, feedback_type, description, related_issue_ids=None, recommendation=None):
        self.feedbacks.append((agent_id, feedback_type, related_issue_ids or []))


def config(agents=("ExplorerAgent", "GoalOrientedAgent", "FrustratedAgent", "AccessibilityAgent")):
    return {"test_id": "test_abc", "target_url": "https://example.com",
            "selected_agents": [{"agent_id": f"agent_{i}", "agent_type": t, "enabled": True} for i, t in enumerate(agents)]}


class SecurityTests(unittest.TestCase):
    def test_password_roundtrip(self):
        h = hash_password("Secret123")
        self.assertTrue(verify_password("Secret123", h))
        self.assertFalse(verify_password("secret123", h))
        self.assertNotIn("Secret123", h)

    def test_garbage_hash_is_rejected(self):
        self.assertFalse(verify_password("x", "not-a-hash"))

    def test_token_roundtrip_and_tamper(self):
        t = create_access_token("user_1")
        self.assertEqual(decode_access_token(t), "user_1")
        self.assertIsNone(decode_access_token(t + "x"))
        self.assertIsNone(decode_access_token("garbage"))

    def test_reset_tokens_are_hashed_and_unique(self):
        a, b = new_reset_token(), new_reset_token()
        self.assertNotEqual(a, b)
        self.assertNotEqual(hash_reset_token(a), a)


class StatsTests(unittest.TestCase):
    def test_empty_has_no_points(self):
        self.assertEqual(stats.weekly_points([], datetime(2026, 11, 28)), [])

    def test_weekly_points(self):
        now = datetime(2026, 11, 28, 12)  # Saturday; week starts Monday Nov 23
        pts = stats.weekly_points([datetime(2026, 11, 24), datetime(2026, 11, 27), datetime(2026, 11, 10)], now)
        self.assertEqual(len(pts), 6)
        self.assertEqual(pts[-1], {"label": "Nov 23", "value": 2})
        self.assertEqual(pts[-3], {"label": "Nov 9", "value": 1})

    def test_count_by_and_status(self):
        self.assertEqual(stats.count_by(["low", "high", "high", "weird"], stats.SEVERITIES), {"low": 1, "medium": 0, "high": 2})
        self.assertEqual(stats.application_status([]), "not_tested")
        self.assertEqual(stats.application_status(["completed"]), "tested")
        self.assertEqual(stats.application_status(["completed", "running"]), "testing")


class DemoEngineTests(unittest.TestCase):
    def run_engine(self, cfg, stop_after=None):
        sink, n = RecordingSink(), {"calls": 0}

        def should_stop():
            n["calls"] += 1
            return stop_after is not None and n["calls"] > stop_after

        DemoEngine(step_delay=0, sleep=lambda _: None).run(cfg, sink, should_stop)
        return sink

    def test_full_run(self):
        s = self.run_engine(config())
        self.assertEqual(len(s.actions), 16)
        self.assertTrue(all(v == "finished" for v in s.statuses.values()))
        self.assertEqual({m[0] for m in s.metrics}, {"page_load_time", "time_to_first_byte", "total_actions", "success_rate"})
        self.assertEqual(len(s.feedbacks), 4)
        self.assertTrue(any(i[0] == "repeated_failure" for i in s.issues))  # FrustratedAgent always fails steps 1-2
        self.assertTrue(any(i[0] == "missing_label" for i in s.issues))

    def test_failed_actions_have_error_info_and_urls_stay_on_target(self):
        s = self.run_engine(config())
        for _, _, url, result, err in s.actions:
            self.assertTrue(url.startswith("https://example.com"))
            self.assertEqual(result == "failure", err is not None)

    def test_deterministic_per_test_id(self):
        a, b = self.run_engine(config()), self.run_engine(config())
        self.assertEqual(a.actions, b.actions)
        self.assertEqual(a.metrics, b.metrics)

    def test_disabled_agent_is_skipped(self):
        cfg = config(("ExplorerAgent", "AccessibilityAgent"))
        cfg["selected_agents"][0]["enabled"] = False
        s = self.run_engine(cfg)
        self.assertEqual(set(s.statuses), {"agent_1"})

    def test_stop_marks_agents_stopped(self):
        s = self.run_engine(config(), stop_after=2)
        self.assertEqual(len(s.actions), 2)
        self.assertIn("stopped", s.statuses.values())
        self.assertEqual(s.metrics, [])

    def test_build_url(self):
        self.assertEqual(build_url("https://example.com/", 1), "https://example.com/products")
        self.assertEqual(build_url("https://example.com/app", 0), "https://example.com/app/")


if __name__ == "__main__":
    unittest.main()
