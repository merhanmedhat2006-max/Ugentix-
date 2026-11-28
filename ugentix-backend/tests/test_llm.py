"""LLM layer tests: provider config, JSON parsing, decision safety, and the whole LLM path with the mock provider.

No network and no API key are used anywhere here: the mock provider answers the same JSON contracts as a real model,
so these tests prove the wiring, not the quality of a real model's answers.
"""
import os
import time
import unittest
from dataclasses import replace
from unittest import mock

from ai_engine.llm.analysis import LLMAnalyzer
from ai_engine.llm.client import LLMClient, LLMConfig, LLMError, parse_json_object
from ai_engine.llm.decider import LLMDecider
from ai_engine.llm.prompts import decide_messages, persona_for
from tests.test_engine import HAVE_BROWSER, Sink

MOCK = LLMConfig(mode="auto", provider="mock", model="mock-llm", max_calls=200)


class ConfigTests(unittest.TestCase):
    def test_gemini_flash_is_the_default_when_only_a_key_is_set(self):
        cfg = LLMConfig.from_env({"GEMINI_API_KEY": "AIzaTESTKEY"})
        self.assertEqual((cfg.provider, cfg.model, cfg.ready), ("gemini", "gemini-2.5-flash", True))
        self.assertIn("googleapis.com", cfg.base_url)

    def test_provider_detection_from_key_shapes(self):
        self.assertEqual(LLMConfig.from_env({"LLM_API_KEY": "sk-ant-x"}).provider, "anthropic")
        self.assertEqual(LLMConfig.from_env({"LLM_API_KEY": "sk-or-x"}).provider, "openai_compatible")
        self.assertEqual(LLMConfig.from_env({"LLM_API_KEY": "sk-or-x"}).base_url, "https://openrouter.ai/api/v1")
        self.assertEqual(LLMConfig.from_env({"LLM_API_KEY": "gsk_x"}).base_url, "https://api.groq.com/openai/v1")
        self.assertEqual(LLMConfig.from_env({"LLM_API_KEY": "sk-x"}).provider, "openai")

    def test_explicit_provider_model_and_analysis_model_win(self):
        cfg = LLMConfig.from_env({"LLM_PROVIDER": "openai", "LLM_API_KEY": "sk-x", "LLM_MODEL": "gpt-4o",
                                  "LLM_ANALYSIS_MODEL": "gpt-4o-mini", "LLM_MAX_CALLS": "7"})
        self.assertEqual((cfg.model, cfg.analysis_model, cfg.max_calls), ("gpt-4o", "gpt-4o-mini", 7))

    def test_no_key_is_not_ready_and_says_why(self):
        cfg = LLMConfig.from_env({})
        self.assertFalse(cfg.ready)
        self.assertIn("GEMINI_API_KEY", cfg.reason())
        self.assertEqual(LLMConfig.from_env({"GEMINI_API_KEY": "AIzaX", "LLM_MODE": "off"}).ready, False)

    def test_openai_compatible_needs_a_base_url(self):
        cfg = LLMConfig.from_env({"LLM_PROVIDER": "openai_compatible", "LLM_MODEL": "llama3", "LLM_BASE_URL": "http://localhost:11434/v1"})
        self.assertTrue(cfg.ready)

    def test_describe_never_contains_the_key(self):
        client = LLMClient(LLMConfig.from_env({"GEMINI_API_KEY": "AIzaSUPERSECRET"}))
        self.assertNotIn("SUPERSECRET", str(client.describe()))


class JsonTests(unittest.TestCase):
    def test_plain_object(self):
        self.assertEqual(parse_json_object('{"action": "finish"}'), {"action": "finish"})

    def test_code_fence_and_chatter(self):
        self.assertEqual(parse_json_object('Here you go:\n```json\n{"a": {"b": 1}}\n```\nDone.'), {"a": {"b": 1}})

    def test_braces_inside_strings(self):
        self.assertEqual(parse_json_object('{"thought": "click the {x} button"}')["thought"], "click the {x} button")

    def test_garbage_raises(self):
        for bad in ("", "no json here", "[1,2,3]"):
            with self.assertRaises(LLMError):
                parse_json_object(bad)


class BudgetTests(unittest.TestCase):
    def test_budget_is_enforced_and_reported(self):
        client = LLMClient(replace(MOCK, max_calls=2))
        system, user = decide_messages("ExplorerAgent", persona_for("ExplorerAgent"), {"elements": []})
        client.complete(system, user)
        client.complete(system, user)
        with self.assertRaises(LLMError):
            client.complete(system, user)
        self.assertTrue(client.budget_exhausted)
        self.assertFalse(client.ready)

    def test_network_failure_is_an_llm_error_not_a_crash(self):
        client = LLMClient(LLMConfig(provider="openai_compatible", model="x", base_url="http://127.0.0.1:9/v1",
                                     api_key="", timeout_s=5))
        with self.assertRaises(LLMError):
            client.complete("s", "u")
        self.assertEqual(client.failures, 1)


class DeciderSafetyTests(unittest.TestCase):
    def setUp(self):
        self.elements = [
            {"id": 1, "kind": "link", "text": "Contact us", "href": "http://site/contact", "risky": False},
            {"id": 2, "kind": "button", "text": "Buy now", "risky": True},
            {"id": 3, "kind": "input", "type": "password", "text": "Password", "sensitive": True},
            {"id": 4, "kind": "input", "type": "email", "text": "Email", "sensitive": False},
        ]
        self.d = LLMDecider(LLMClient(MOCK), "ExplorerAgent", persona_for("ExplorerAgent"), "http://site/")

    def test_safe_click_and_fill_pass(self):
        self.assertEqual(self.d.validate({"action": "click", "target": 1}, self.elements).target, 1)
        self.assertEqual(self.d.validate({"action": "fill", "target": 4, "value": "a@b.com"}, self.elements).value, "a@b.com")

    def test_risky_click_is_blocked(self):
        self.assertIn("risky", self.d.validate({"action": "click", "target": 2}, self.elements).blocked)

    def test_credential_fill_is_blocked(self):
        self.assertIn("never filled", self.d.validate({"action": "fill", "target": 3, "value": "hunter2"}, self.elements).blocked)

    def test_unknown_element_and_action(self):
        self.assertTrue(self.d.validate({"action": "click", "target": 99}, self.elements).blocked)
        self.assertEqual(self.d.validate({"action": "rm -rf", "target": 1}, self.elements).action, "finish")

    def test_leaving_the_site_is_blocked(self):
        self.assertTrue(self.d.validate({"action": "goto", "url": "http://evil.example/"}, self.elements).blocked)
        self.assertIsNone(self.d.validate({"action": "goto", "url": "http://site/pricing"}, self.elements).blocked)


class PersonaTests(unittest.TestCase):
    def test_custom_persona_is_used_in_the_prompt(self):
        p = persona_for("FrustratedAgent", {"persona_name": "Rushed parent", "persona_description": "Shopping with a toddler."})
        self.assertEqual(p["name"], "Rushed parent")
        system, user = decide_messages("FrustratedAgent", p, {"elements": []})
        self.assertIn("Rushed parent", system)
        self.assertIn("Shopping with a toddler", system)
        self.assertIn('"task": "decide"', user)


class MockProviderTests(unittest.TestCase):
    def test_mock_answers_every_task(self):
        from ai_engine.llm.mock import mock_complete
        from ai_engine.llm.prompts import analysis_messages, feedback_messages, goal_messages, report_messages
        self.assertEqual(mock_complete("", '{"task": "goal_plan", "goals": ["Find pricing"]}')[0][:1], "{")
        self.assertIn("issues", mock_complete("", analysis_messages({"site": "s", "issues": []})[1])[0])
        self.assertIn("messages", mock_complete("", feedback_messages({"messages": []})[1])[0])
        self.assertIn("executive_summary", mock_complete("", report_messages({"site": "s"})[1])[0])

    def test_analyzer_enriches_findings(self):
        from ai_engine.detector import Finding
        a = LLMAnalyzer(LLMClient(MOCK))
        out = a.enrich_findings([Finding("usability", "low", "A button did nothing.", "http://s/", "agent_1")], "http://s/")
        self.assertTrue(out[0].description.startswith("AI review:"))
        self.assertTrue(out[0].recommendation)


@unittest.skipUnless(HAVE_BROWSER, "Playwright Chromium not installed")
class MockLlmEngineTests(unittest.TestCase):
    def test_full_engine_run_with_mock_llm(self):
        from tests import sample_site
        from ai_engine.engine import RealEngine
        srv, url = sample_site.start()
        try:
            sink = Sink()
            RealEngine(allow_private=True, headless=True, llm_config=MOCK).run({
                "test_id": "test_mock_llm", "target_url": url,
                "selected_agents": [{"agent_id": f"a{i}", "agent_type": t, "enabled": True} for i, t in
                                    enumerate(["ExplorerAgent", "GoalOrientedAgent", "FrustratedAgent", "AccessibilityAgent"])],
                "testing_goals": ["Locate the contact page", "Find the pricing page"],
                "simulation_settings": {"step_delay_ms": 0, "max_pages": 3},
            }, sink, lambda: False)
        finally:
            srv.shutdown()
        self.assertEqual(set(sink.status.values()), {"finished"}, sink.status)
        llm = sink.summary["llm"]
        self.assertEqual(llm["mode"], "llm")
        self.assertGreater(llm["calls"], 10)
        self.assertEqual(llm["failures"], 0)
        # the LLM decided the steps, and its analysis rewrote the issue descriptions
        self.assertTrue(any("LLM:" in a[2] for a in sink.actions if a[1] in ("click", "input", "keyboard_navigation")))
        self.assertTrue(any(i[1].startswith("AI review:") for i in sink.issues))
        # report writer output
        self.assertTrue(sink.summary.get("executive_summary"))
        self.assertTrue(sink.summary.get("top_priorities"))
        self.assertTrue(any("LLM-driven run" in n for n in sink.summary["notes"]))

    def test_agent_falls_back_when_every_call_fails(self):
        from tests import sample_site
        from ai_engine.engine import RealEngine
        broken = LLMConfig(provider="openai_compatible", model="x", base_url="http://127.0.0.1:9/v1", timeout_s=5, max_calls=3)
        srv, url = sample_site.start()
        try:
            sink = Sink()
            RealEngine(allow_private=True, headless=True, llm_config=broken).run({
                "test_id": "test_broken_llm", "target_url": url,
                "selected_agents": [{"agent_id": "a0", "agent_type": "ExplorerAgent", "enabled": True}],
                "testing_goals": [], "simulation_settings": {"step_delay_ms": 0, "max_pages": 2},
            }, sink, lambda: False)
        finally:
            srv.shutdown()
        self.assertEqual(sink.status["a0"], "finished")
        self.assertGreater(len(sink.actions), 1)
        self.assertTrue(any("model call(s) failed" in n for n in sink.summary["notes"]))
        self.assertEqual(sink.summary["llm"]["mode"], "rule_based")
        self.assertGreater(sink.summary["llm"]["fallback_steps"], 0)


@unittest.skipUnless(HAVE_BROWSER, "needs fastapi + Playwright Chromium")
class ApiChainWithMockLlm(unittest.TestCase):
    """HTTP API -> backend -> runner -> RealEngine -> LLM (mock) -> Chromium -> report, with the LLM path enabled."""

    def test_full_flow_reports_llm_mode(self):
        from fastapi.testclient import TestClient
        from app.main import app
        import app.config as app_config, app.engine as app_engine, app.routers.tests as tests_router
        from tests import sample_site

        srv, url = sample_site.start()
        real = replace(app_config.settings, engine_mode="real", allow_private_targets=True)
        try:
            with mock.patch.dict(os.environ, {"LLM_PROVIDER": "mock", "LLM_API_KEY": ""}, clear=False), \
                    mock.patch.object(app_engine, "settings", real), mock.patch.object(tests_router, "settings", real), \
                    TestClient(app) as c:
                tok = c.post("/api/auth/signup", json={"full_name": "LLM User", "email": "e2e-llm@example.com",
                                                       "password": "Secret123", "terms_accepted": True}).json()["access_token"]
                h = {"Authorization": f"Bearer {tok}"}
                application = c.post("/api/applications", headers=h, json={"application_name": "Sample LLM",
                                                                           "target_url": url, "description": ""}).json()
                agents = [{"agent_id": f"a{i}", "agent_type": t,
                           "agent_settings": {"persona_name": "Custom persona"} if i == 0 else {}, "enabled": True}
                          for i, t in enumerate(["ExplorerAgent", "GoalOrientedAgent"])]
                r = c.post("/api/tests", headers=h, json={"application_id": application["application_id"], "test_configuration": {
                    "target_url": url, "selected_agents": agents, "testing_goals": ["Locate the contact page"],
                    "simulation_settings": {"step_delay_ms": 0, "max_pages": 2}}})
                self.assertEqual(r.status_code, 202, r.text)
                sim_id = r.json()["simulation_id"]
                end = time.time() + 90
                live = {}
                while time.time() < end:
                    live = c.get(f"/api/simulations/{sim_id}/live", headers=h).json()
                    if live["simulation_status"] in ("completed", "failed"):
                        break
                    time.sleep(0.3)
                self.assertEqual(live["simulation_status"], "completed", live)
                rep = c.get(f"/api/reports/report_{sim_id}", headers=h).json()
                summary = rep["summary"]
                self.assertEqual(summary["llm"]["mode"], "llm")
                self.assertEqual(summary["llm"]["provider"], "mock")
                self.assertGreater(summary["llm"]["calls"], 0)
                self.assertTrue(summary.get("executive_summary"))
                self.assertTrue(summary.get("top_priorities"))
                self.assertTrue(rep["detected_issues"])
        finally:
            srv.shutdown()


class EngineInfoTests(unittest.TestCase):
    def test_engine_info_endpoint_reports_llm_mode(self):
        from fastapi.testclient import TestClient
        from app.main import app
        with mock.patch.dict(os.environ, {"LLM_PROVIDER": "mock", "LLM_API_KEY": ""}, clear=False):
            with TestClient(app) as c:
                info = c.get("/api/engine/info").json()
        self.assertEqual(info["llm"]["mode"], "llm")
        self.assertNotIn("api_key", info["llm"])

    def test_engine_info_endpoint_reports_rule_based_without_a_key(self):
        from fastapi.testclient import TestClient
        from app.main import app
        env = {k: "" for k in ("LLM_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
                               "OPENROUTER_API_KEY", "GROQ_API_KEY", "LLM_BASE_URL", "LLM_PROVIDER")}
        with mock.patch.dict(os.environ, env, clear=False):
            with TestClient(app) as c:
                info = c.get("/api/engine/info").json()
        self.assertEqual(info["llm"]["mode"], "rule_based")
        self.assertIn("GEMINI_API_KEY", info["llm"]["reason"])


if __name__ == "__main__":
    unittest.main()
