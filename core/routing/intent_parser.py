# ========================================================================
# EVE Intent Parser — Clean Build
# ========================================================================
# Deterministic rule-based intent classification.
# No LLM calls. No EVE11 dependencies.
# ========================================================================

from typing import Tuple


class IntentParser:
    """
    Classifies user input into (intent_type, intent_value) tuples.
    Pure deterministic — no external dependencies.
    """

    PREFIXES = {
        "claude:":       "claude",
        "hq ":           "hybrid_query",
        "skill ":        "skill",
        "AIPE:":         "aipe",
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

    def parse(self, raw: str) -> Tuple[str, str]:
        text = raw.strip()
        lower = text.lower()

        # Explicit prefixes
        for prefix, intent in self.PREFIXES.items():
            if lower.startswith(prefix.lower()):
                return intent, text[len(prefix):].strip()

        # Exact match
        for keywords, intent in self.KEYWORD_MAP.items():
            if lower in keywords:
                return intent, text

        # Keyword scan
        for keywords, intent in self.KEYWORD_MAP.items():
            for kw in keywords:
                if kw in lower:
                    return intent, text

        return "chat", text
