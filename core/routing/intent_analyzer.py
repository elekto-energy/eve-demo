# ========================================================================
# EVE Intent Analyzer — Clean Build
# ========================================================================
# Deterministic rule-based intent classification.
# No LLM calls. No external dependencies.
# ========================================================================

from typing import Tuple


class IntentAnalyzer:
    """
    Classifies user input into (intent_type, intent_value) tuples.
    Pure deterministic — no external dependencies.
    """

    PREFIXES = {
        "claude:": "claude",
        "hq ":     "retrieval",
        "skill ":  "skill",
    }

    KEYWORD_MAP = {
        ("bygg", "build", "skapa", "create", "generera", "generate"): "build",
        ("fixa", "fix", "patcha", "patch"):                            "patch",
        ("förklara", "explain", "vad är", "what is"):                  "explain",
        ("analysera", "analyze", "granska", "review"):                 "analyze",
        ("status",):                                                    "status",
        ("hjälp", "help", "?"):                                        "help",
        ("exit", "quit", "q", "avsluta"):                              "exit",
        ("claude",):                                                    "switch_claude",
        ("qwen", "local"):                                              "switch_qwen",
    }

    def analyze(self, raw: str) -> Tuple[str, str]:
        """
        Analyze user input.

        Returns:
            (intent_type, intent_value)
        """
        text = raw.strip()
        lower = text.lower()

        for prefix, intent in self.PREFIXES.items():
            if lower.startswith(prefix.lower()):
                return intent, text[len(prefix):].strip()

        for keywords, intent in self.KEYWORD_MAP.items():
            if lower in keywords:
                return intent, ""

        for keywords, intent in self.KEYWORD_MAP.items():
            for kw in keywords:
                if lower.startswith(kw + " "):
                    # Strip the keyword from the value
                    return intent, text[len(kw):].strip()
                if lower == kw:
                    return intent, ""

        return "chat", text

    # Backward-compat alias
    def parse(self, raw: str) -> Tuple[str, str]:
        return self.analyze(raw)
