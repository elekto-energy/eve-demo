# ========================================================================
# EVE EscalationEngine — Clean Build
# ========================================================================
# Multi-tier LLM escalation: Local 7B → Local 32B → Claude API
#
# Design:
# - Tier 1 (7B):   Fast, cheap. Handles simple queries (~3s)
# - Tier 2 (32B):  Capable. Handles complex queries (~30s)
# - Tier 3 (Claude): Authoritative fallback via API (~5s)
#
# No RAG, no embeddings, no heavy deps at import time.
# ========================================================================

import os
import requests
from typing import Optional


class EscalationEngine:
    """
    Multi-tier LLM escalation engine.

    Tries models in order, escalating on failure or timeout.
    Emits CAS signals at each transition point.
    """

    TIER_1_MODEL = "qwen2.5-coder-7b-instruct"
    TIER_2_MODEL = "qwen2.5-coder-32b-instruct"
    TIER_3_MODEL = "claude-sonnet-4-20250514"

    LMSTUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"
    CLAUDE_URL   = "https://api.anthropic.com/v1/messages"

    def __init__(self, config: dict = None):
        self._config = config or {}
        self._system_prompt = self._default_system_prompt()
        self._trace: list = []   # trace log for this session
        self.trace_enabled: bool = False

        # CAS — optional, non-blocking
        try:
            from EVE.core.cas import emit, CASEvent, Chain, Severity
            self._emit = emit
            self._CASEvent = CASEvent
            self._Chain = Chain
            self._Severity = Severity
            self._cas = True
        except Exception:
            self._cas = False

        print("[EscalationEngine] Ready (Tier 1→2→3)")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def ask_claude(self, prompt: str) -> dict:
        """Force Claude API directly — skip Tier 1 and Tier 2."""
        result = self._call_claude(prompt)
        if result["ok"]:
            return self._success(result["text"], "tier3_claude", self.TIER_3_MODEL, ["tier3_claude"])
        return {"ok": False, "result": result.get("error", "Claude API failed"), "escalation_path": ["tier3_claude"]}

    def ask(self, prompt: str, complexity: str = "auto") -> dict:
        """
        Route prompt through escalation tiers.

        Returns:
            dict with 'result', 'tier', 'model', 'escalation_path'
            and 'trace' if trace_enabled
        """
        if complexity == "auto":
            complexity = self._detect_complexity(prompt)

        self._trace = []  # reset per call
        path = []

        self._log_trace("start", f"complexity={complexity}, prompt_len={len(prompt)}")

        # Tier 1: 7B local
        if complexity in ("simple", "auto"):
            self._log_trace("tier1_attempt", f"model={self.TIER_1_MODEL}")
            result = self._call_lmstudio(self.TIER_1_MODEL, prompt, timeout=15)
            path.append("tier1_7b")
            if result["ok"]:
                self._log_trace("tier1_success", f"response_len={len(result['text'])}")
                return self._success(result["text"], "tier1_7b", self.TIER_1_MODEL, path)
            self._log_trace("tier1_failed", result.get("error", "unknown"))
            print(f"[EscalationEngine] Tier 1 failed → escalating")

        # Tier 2: 32B local
        self._log_trace("tier2_attempt", f"model={self.TIER_2_MODEL}")
        result = self._call_lmstudio(self.TIER_2_MODEL, prompt, timeout=90)
        path.append("tier2_32b")
        if result["ok"]:
            self._log_trace("tier2_success", f"response_len={len(result['text'])}")
            return self._success(result["text"], "tier2_32b", self.TIER_2_MODEL, path)
        self._log_trace("tier2_failed", result.get("error", "unknown"))
        print(f"[EscalationEngine] Tier 2 failed → escalating to Claude")

        # Tier 3: Claude API
        self._log_trace("tier3_attempt", f"model={self.TIER_3_MODEL}")
        result = self._call_claude(prompt)
        path.append("tier3_claude")
        if result["ok"]:
            self._log_trace("tier3_success", f"response_len={len(result['text'])}")
            return self._success(result["text"], "tier3_claude", self.TIER_3_MODEL, path)
        self._log_trace("tier3_failed", result.get("error", "unknown"))

        # All tiers failed
        self._log_trace("all_failed", "no tier succeeded")
        return {
            "ok":             False,
            "result":         "All escalation tiers failed.",
            "escalation_path": path,
            "trace":          self._trace if self.trace_enabled else [],
        }

    # ------------------------------------------------------------------
    # Internal: LM Studio call
    # ------------------------------------------------------------------

    def _call_lmstudio(self, model: str, prompt: str, timeout: int = 30) -> dict:
        try:
            r = requests.post(
                self.LMSTUDIO_URL,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": self._system_prompt},
                        {"role": "user",   "content": prompt},
                    ],
                    "temperature": 0.2,
                },
                timeout=timeout,
            )
            if r.status_code != 200:
                return {"ok": False, "error": f"HTTP {r.status_code}"}
            text = r.json()["choices"][0]["message"]["content"]
            return {"ok": True, "text": text}
        except requests.exceptions.Timeout:
            return {"ok": False, "error": "timeout"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ------------------------------------------------------------------
    # Internal: Claude API call
    # ------------------------------------------------------------------

    def _call_claude(self, prompt: str) -> dict:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            return {"ok": False, "error": "ANTHROPIC_API_KEY not set"}
        try:
            r = requests.post(
                self.CLAUDE_URL,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": self.TIER_3_MODEL,
                    "max_tokens": 4096,
                    "system": self._system_prompt,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=60,
            )
            if r.status_code != 200:
                return {"ok": False, "error": f"HTTP {r.status_code}"}
            text = r.json()["content"][0]["text"]
            return {"ok": True, "text": text}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ------------------------------------------------------------------
    # Internal: complexity detection
    # ------------------------------------------------------------------

    def _detect_complexity(self, prompt: str) -> str:
        p = prompt.lower()
        complex_triggers = [
            "arkitektur", "architecture", "system", "pipeline",
            "komplett", "complete", "bygg", "build", "agent", "engine",
            "refaktorera", "refactor", "integration", "api design",
        ]
        if any(t in p for t in complex_triggers):
            return "complex"
        if len(prompt.split()) > 40:
            return "medium"
        return "simple"

    # ------------------------------------------------------------------
    # Internal: helpers
    # ------------------------------------------------------------------

    def _log_trace(self, event: str, detail: str = ""):
        """Append a trace event. Always collected, only exposed if trace_enabled."""
        import datetime
        self._trace.append({
            "event":  event,
            "detail": detail,
            "ts":     datetime.datetime.now(datetime.timezone.utc).isoformat(),
        })

    def get_trace(self) -> list:
        """Return the trace log from the last ask() call."""
        return list(self._trace)

    def enable_trace(self):
        self.trace_enabled = True
        print("[EscalationEngine] Trace mode ON")

    def disable_trace(self):
        self.trace_enabled = False
        print("[EscalationEngine] Trace mode OFF")

    def _success(self, text: str, tier: str, model: str, path: list) -> dict:
        return {
            "ok":             True,
            "result":         text,
            "tier":           tier,
            "model":          model,
            "escalation_path": path,
            "trace":          self._trace if self.trace_enabled else [],
        }

    def _default_system_prompt(self) -> str:
        return (
            "You are EVE — Evidence & Verification Engine. "
            "A deterministic AI governance platform where AI proposes, "
            "humans decide, and all actions are audited. "
            "Answer precisely and technically. Prefer structured output."
        )
