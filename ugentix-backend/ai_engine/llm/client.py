"""LLM client for the UGENTIX AI Engine.

One small, dependency-free (standard library) client that talks to a chat/completion API and keeps the
provider pluggable. Everything is configured with environment variables, so the same package runs with Gemini
(the default: Gemini 2.5 Flash), OpenAI, Anthropic, any OpenAI-compatible endpoint (OpenRouter, Groq, Ollama,
LM Studio...) or a deterministic mock used by the tests.

Environment variables
---------------------
LLM_MODE            auto (default) | off | require
                    auto    = use the LLM when a key/base URL is configured, otherwise rule-based agents
                    off     = always rule-based
                    require = refuse to run without an LLM (the simulation fails with a clear message)
LLM_PROVIDER        gemini (default) | openai | anthropic | openai_compatible | mock  (empty = detect from the key)
LLM_API_KEY         the API key. GEMINI_API_KEY / GOOGLE_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY /
                    OPENROUTER_API_KEY / GROQ_API_KEY are accepted too.
LLM_MODEL           model used for the agents' step decisions   (default: gemini-2.5-flash)
LLM_ANALYSIS_MODEL  optional stronger model for issue analysis / report writing (default: LLM_MODEL)
LLM_BASE_URL        override the API base URL (needed for openai_compatible endpoints)
LLM_TIMEOUT_SECONDS request timeout (default 45)
LLM_MAX_CALLS       hard cap on model calls per simulation (default 150)
LLM_MAX_RETRIES     retries per call on 429/5xx/network errors (default 4). On 429 the provider's
                    retryDelay hint is honored (Gemini sends one), so a per-minute quota pauses and
                    resumes instead of failing the step.
LLM_MIN_INTERVAL_SECONDS  optional pacing between calls (default 0). Set ~13 for the Gemini free
                    tier's 5-requests-per-minute limit if you want fully LLM-driven runs, at the
                    cost of longer simulations.
LLM_MAX_OUTPUT_TOKENS  max tokens per reply (default 800)
LLM_TEMPERATURE     sampling temperature (default 0.3)

Nothing here reads or prints the key: it is only put in the request header/query by the provider functions.
"""
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class LLMError(Exception):
    """A model call failed (network, auth, quota, bad JSON...). Callers fall back to the rule-based path."""


DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "openai_compatible": "",
    "mock": "mock-llm",
}
KEY_ENV_NAMES = ("LLM_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
                 "OPENROUTER_API_KEY", "GROQ_API_KEY")
DEFAULT_BASE_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "openai_compatible": "",
}


def detect_provider(key: str, base_url: str = "") -> str:
    """Best guess from the key shape (only used when LLM_PROVIDER is empty)."""
    k = (key or "").strip()
    if k == "mock":
        return "mock"
    if k.startswith("AIza"):
        return "gemini"
    if k.startswith("sk-ant-"):
        return "anthropic"
    if k.startswith("sk-or-"):
        return "openai_compatible"
    if k.startswith("gsk_"):
        return "openai_compatible"
    if k.startswith("sk-"):
        return "openai"
    if base_url:
        return "openai_compatible"
    return "gemini"


@dataclass
class LLMConfig:
    mode: str = "auto"                 # auto | off | require
    provider: str = "gemini"
    model: str = "gemini-2.5-flash"
    analysis_model: str = ""           # empty -> same as model
    api_key: str = ""
    base_url: str = ""
    timeout_s: float = 45.0
    max_calls: int = 150
    max_output_tokens: int = 800
    temperature: float = 0.3
    max_retries: int = 4              # retries per call on 429/5xx/network errors
    min_interval_s: float = 0.0       # pacing: minimum seconds between calls (free-tier quotas)

    @classmethod
    def from_env(cls, env=None) -> "LLMConfig":
        e = os.environ if env is None else env
        get = lambda name, default="": (e.get(name) or default).strip()  # noqa: E731
        mode = (get("LLM_MODE", "auto") or "auto").lower()
        if mode not in ("auto", "off", "require"):
            mode = "auto"
        key = ""
        for name in KEY_ENV_NAMES:
            if get(name):
                key = get(name)
                break
        base_url = get("LLM_BASE_URL")
        provider = get("LLM_PROVIDER").lower()
        if provider not in DEFAULT_MODELS:
            provider = detect_provider(key, base_url) if (key or base_url) else "gemini"
        if provider == "openai_compatible" and not base_url:
            if key.startswith("sk-or-"):
                base_url = "https://openrouter.ai/api/v1"
            elif key.startswith("gsk_"):
                base_url = "https://api.groq.com/openai/v1"
            else:
                base_url = DEFAULT_BASE_URLS["openai_compatible"]
        model = get("LLM_MODEL") or DEFAULT_MODELS.get(provider, "")
        try:
            timeout_s = float(get("LLM_TIMEOUT_SECONDS", "45") or 45)
            max_calls = int(get("LLM_MAX_CALLS", "150") or 150)
            max_tokens = int(get("LLM_MAX_OUTPUT_TOKENS", "800") or 800)
            temperature = float(get("LLM_TEMPERATURE", "0.3") or 0.3)
            max_retries = int(get("LLM_MAX_RETRIES", "4") or 4)
            min_interval = float(get("LLM_MIN_INTERVAL_SECONDS", "0") or 0)
        except ValueError:
            timeout_s, max_calls, max_tokens, temperature, max_retries, min_interval = 45.0, 150, 800, 0.3, 4, 0.0
        return cls(mode=mode, provider=provider, model=model, analysis_model=get("LLM_ANALYSIS_MODEL"),
                   api_key=key, base_url=base_url or DEFAULT_BASE_URLS.get(provider, ""),
                   timeout_s=max(5.0, min(120.0, timeout_s)), max_calls=max(1, min(1000, max_calls)),
                   max_output_tokens=max(64, min(4000, max_tokens)), temperature=max(0.0, min(1.5, temperature)),
                   max_retries=max(0, min(8, max_retries)), min_interval_s=max(0.0, min(60.0, min_interval)))

    @property
    def ready(self) -> bool:
        """True when this configuration can actually call a model."""
        if self.mode == "off":
            return False
        if self.provider == "mock":
            return True
        if self.provider == "openai_compatible":
            return bool(self.base_url) and bool(self.model)
        return bool(self.api_key) and bool(self.model)

    def reason(self) -> str:
        if self.mode == "off":
            return "LLM_MODE=off, so the rule-based agents are used."
        if self.provider == "mock":
            return "Mock LLM provider (tests only, no network calls)."
        if not self.api_key and self.provider != "openai_compatible":
            return "No API key configured (set GEMINI_API_KEY in .env), so the rule-based agents are used."
        if not self.model:
            return "No model configured (set LLM_MODEL), so the rule-based agents are used."
        return f"Using {self.provider}/{self.model}."


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    raw: dict = field(default_factory=dict)


class LLMClient:
    """Synchronous chat client with a per-simulation call budget and usage counters."""

    def __init__(self, config: LLMConfig | None = None):
        self.cfg = config or LLMConfig.from_env()
        self.calls = 0
        self.failures = 0
        self.fallback_steps = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.budget_exhausted = False

    # --- status ---
    @property
    def ready(self) -> bool:
        return self.cfg.ready and not self.budget_exhausted

    def describe(self) -> dict:
        return {
            # "llm" only when the model actually answered at least once; a run where every call failed is rule-based.
            "mode": "llm" if (self.cfg.ready and self.calls > 0) else "rule_based",
            "provider": self.cfg.provider,
            "model": self.cfg.model,
            "analysis_model": self.cfg.analysis_model or self.cfg.model,
            "reason": self.cfg.reason(),
            "calls": self.calls,
            "failures": self.failures,
            "fallback_steps": self.fallback_steps,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "max_calls": self.cfg.max_calls,
            "budget_exhausted": self.budget_exhausted,
        }

    # --- public API ---
    def complete(self, system: str, user: str, model: str | None = None, max_tokens: int | None = None,
                 temperature: float | None = None) -> LLMResult:
        if not self.cfg.ready:
            raise LLMError(self.cfg.reason())
        if self.calls >= self.cfg.max_calls:
            self.budget_exhausted = True
            raise LLMError(f"The LLM call budget for this simulation ({self.cfg.max_calls} calls) is used up.")
        model = model or self.cfg.model
        last: Exception | None = None
        for attempt in range(self.cfg.max_retries + 1):
            self._pace()
            t0 = time.perf_counter()
            try:
                if self.cfg.provider == "mock":
                    from .mock import mock_complete
                    text, usage = mock_complete(system, user)
                elif self.cfg.provider == "gemini":
                    text, usage = self._gemini(system, user, model, max_tokens, temperature)
                elif self.cfg.provider == "anthropic":
                    text, usage = self._anthropic(system, user, model, max_tokens, temperature)
                else:
                    text, usage = self._openai(system, user, model, max_tokens, temperature)
                self.calls += 1
                self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
                self.completion_tokens += int(usage.get("completion_tokens") or 0)
                return LLMResult(text, self.cfg.provider, model, int(usage.get("prompt_tokens") or 0),
                                 int(usage.get("completion_tokens") or 0),
                                 round((time.perf_counter() - t0) * 1000, 1))
            except LLMError as e:
                last = e
                if attempt < self.cfg.max_retries and _retryable(str(e)):
                    time.sleep(_retry_delay(str(e), attempt))
                    continue
                break
        self.failures += 1
        raise LLMError(str(last) if last else "The model call failed.")

    def _pace(self) -> None:
        """Optional minimum spacing between calls, for strict per-minute quotas (Gemini free tier)."""
        if self.cfg.min_interval_s > 0:
            since = time.monotonic() - getattr(self, "_last_call_at", 0.0)
            if getattr(self, "_last_call_at", None) is not None and since < self.cfg.min_interval_s:
                time.sleep(self.cfg.min_interval_s - since)
        self._last_call_at = time.monotonic()

    def complete_json(self, system: str, user: str, model: str | None = None, max_tokens: int | None = None,
                      temperature: float | None = None) -> dict:
        res = self.complete(system, user, model=model, max_tokens=max_tokens, temperature=temperature)
        return parse_json_object(res.text)

    def analysis_json(self, system: str, user: str) -> dict:
        """Same as complete_json but on the analysis model (a stronger model when one is configured)."""
        return self.complete_json(system, user, model=self.cfg.analysis_model or self.cfg.model, max_tokens=1400)

    # --- providers ---
    def _post(self, url: str, payload: dict, headers: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=self.cfg.timeout_s) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:400]
            raise LLMError(f"HTTP {e.code}: {body}") from e
        except urllib.error.URLError as e:
            raise LLMError(f"Network error: {str(e.reason)[:200]}") from e
        except Exception as e:  # timeout, bad JSON, ...
            raise LLMError(str(e)[:250]) from e

    def _gemini(self, system, user, model, max_tokens, temperature):
        base = (self.cfg.base_url or DEFAULT_BASE_URLS["gemini"]).rstrip("/")
        url = f"{base}/models/{model}:generateContent?key={self.cfg.api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": self.cfg.temperature if temperature is None else temperature,
                                 "maxOutputTokens": max_tokens or self.cfg.max_output_tokens,
                                 "responseMimeType": "application/json"},
        }
        data = self._post(url, payload, {})
        try:
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError):
            raise LLMError(f"Unexpected Gemini response: {json.dumps(data)[:300]}")
        usage = data.get("usageMetadata") or {}
        return text, {"prompt_tokens": usage.get("promptTokenCount", 0), "completion_tokens": usage.get("candidatesTokenCount", 0)}

    def _openai(self, system, user, model, max_tokens, temperature):
        base = (self.cfg.base_url or DEFAULT_BASE_URLS["openai"]).rstrip("/")
        payload = {"model": model, "temperature": self.cfg.temperature if temperature is None else temperature,
                   "max_tokens": max_tokens or self.cfg.max_output_tokens,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if self.cfg.provider == "openai":
            payload["response_format"] = {"type": "json_object"}
        data = self._post(f"{base}/chat/completions", payload, {"Authorization": f"Bearer {self.cfg.api_key}"})
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise LLMError(f"Unexpected OpenAI-compatible response: {json.dumps(data)[:300]}")
        usage = data.get("usage") or {}
        return text, {"prompt_tokens": usage.get("prompt_tokens", 0), "completion_tokens": usage.get("completion_tokens", 0)}

    def _anthropic(self, system, user, model, max_tokens, temperature):
        base = (self.cfg.base_url or DEFAULT_BASE_URLS["anthropic"]).rstrip("/")
        payload = {"model": model, "system": system, "max_tokens": max_tokens or self.cfg.max_output_tokens,
                   "temperature": self.cfg.temperature if temperature is None else temperature,
                   "messages": [{"role": "user", "content": user}]}
        data = self._post(f"{base}/messages", payload,
                          {"x-api-key": self.cfg.api_key, "anthropic-version": "2023-06-01"})
        try:
            text = "".join(b.get("text", "") for b in data["content"])
        except (KeyError, TypeError):
            raise LLMError(f"Unexpected Anthropic response: {json.dumps(data)[:300]}")
        usage = data.get("usage") or {}
        return text, {"prompt_tokens": usage.get("input_tokens", 0), "completion_tokens": usage.get("output_tokens", 0)}


def _retryable(message: str) -> bool:
    m = message.lower()
    return any(x in m for x in ("429", "500", "502", "503", "504", "network error", "timed out", "timeout"))


def _retry_delay(message: str, attempt: int) -> float:
    """Seconds to wait before retrying: the provider's hint when present (Gemini sends retryDelay), else backoff."""
    import re
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', message)
    if m:
        return min(90.0, float(m.group(1)) + 1.0)
    return min(60.0, 5.0 * (2 ** attempt))


def parse_json_object(text: str) -> dict:
    """Extracts the first JSON object from a model reply (tolerates code fences and chatter)."""
    if not text:
        raise LLMError("The model returned an empty reply.")
    s = text.strip()
    if s.startswith("```"):
        s = s.split("```")[1] if len(s.split("```")) > 1 else s
        if s.lstrip().lower().startswith("json"):
            s = s.lstrip()[4:]
    start, depth, in_str, esc = None, 0, False, False
    for i, ch in enumerate(s):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if start is None:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    obj = json.loads(s[start:i + 1])
                except json.JSONDecodeError as e:
                    raise LLMError(f"The model returned invalid JSON: {e}") from e
                if not isinstance(obj, dict):
                    raise LLMError("The model returned JSON that is not an object.")
                return obj
    raise LLMError("The model reply did not contain a JSON object.")
