# ========================================================================
# ValidatorAgent — Clean Build
# ========================================================================
# Validates output from other agents before it reaches the user.
# This is EVE's differentiator — AI output is never trusted blindly.
#
# Runs after EscalationEngine or CodeReviewAgent.
# Result is recorded in ExecutionLedger.
# ========================================================================

from dataclasses import dataclass
from typing import Optional


@dataclass
class ValidationResult:
    approved: bool
    reason:   str
    score:    int       # 0-100
    checks:   dict      # individual check results

    def verdict(self) -> str:
        return "APPROVED" if self.approved else "REJECTED"

    def format(self) -> str:
        lines = [
            f"[ValidatorAgent] Verdict: {self.verdict()}",
            f"Score: {self.score}/100",
            f"Reason: {self.reason}",
            "",
            "Checks:",
        ]
        for check, passed in self.checks.items():
            mark = "✓" if passed else "✗"
            lines.append(f"  {mark} {check}")
        return "\n".join(lines)


class ValidatorAgent:
    """
    Validates agent output before delivery.

    Checks:
    - Minimum length (not empty/too short)
    - No error markers in output
    - No hallucination markers (I don't know, I cannot, etc.)
    - Coherence (output relates to input)
    - No sensitive data patterns (API keys, passwords)

    Used after:
    - EscalationEngine (LLM output)
    - CodeReviewAgent (review output)
    - Any agent that produces text output
    """

    NAME = "validator"

    MIN_LENGTH       = 20
    REJECTION_PHRASES = [
        "i don't know",
        "i cannot",
        "i'm unable",
        "as an ai",
        "i apologize",
        "i'm sorry, but",
    ]
    SENSITIVE_PATTERNS = [
        r"sk-[a-zA-Z0-9]{20,}",          # OpenAI key
        r"sk-ant-[a-zA-Z0-9\-]{20,}",    # Anthropic key
        r"password\s*=\s*['\"][^'\"]+['\"]",
        r"api_key\s*=\s*['\"][^'\"]+['\"]",
    ]

    def run(self, output: str, context: str = "") -> ValidationResult:
        """
        Validate output text.

        Args:
            output:  The text to validate
            context: Original input (used for coherence check)

        Returns:
            ValidationResult
        """
        import re

        checks = {}
        reasons = []

        # 1. Minimum length
        checks["minimum_length"] = len(output.strip()) >= self.MIN_LENGTH
        if not checks["minimum_length"]:
            reasons.append(f"Output too short ({len(output.strip())} chars, min {self.MIN_LENGTH})")

        # 2. No rejection phrases
        lower = output.lower()
        has_rejection = any(p in lower for p in self.REJECTION_PHRASES)
        checks["no_rejection_phrases"] = not has_rejection
        if has_rejection:
            reasons.append("Output contains refusal/uncertainty phrases")

        # 3. No sensitive data
        has_sensitive = any(re.search(p, output) for p in self.SENSITIVE_PATTERNS)
        checks["no_sensitive_data"] = not has_sensitive
        if has_sensitive:
            reasons.append("Output may contain sensitive data (API keys/passwords)")

        # 4. Not just whitespace/punctuation
        meaningful = re.sub(r"[\s\W]", "", output)
        checks["has_meaningful_content"] = len(meaningful) >= 10
        if not checks["has_meaningful_content"]:
            reasons.append("Output lacks meaningful content")

        # 5. Basic coherence — output must reference something from input
        # We use a broad check: any shared token >= 3 chars, OR output contains
        # known review markers (which inherently relate to code input)
        if context:
            ctx_tokens = set(w for w in re.sub(r'[^\w]', ' ', context.lower()).split() if len(w) >= 3)
            out_tokens = set(w for w in re.sub(r'[^\w]', ' ', output.lower()).split()  if len(w) >= 3)
            overlap = len(ctx_tokens & out_tokens)
            # Review markers count as coherent — they are always about the input
            review_markers = any(m in output.lower() for m in [
                "approved", "rejected", "issue", "score", "verdict",
                "warning", "error", "function", "syntax", "line"
            ])
            checks["coherent_with_input"] = overlap >= 1 or review_markers
            if not checks["coherent_with_input"]:
                reasons.append("Output does not appear to relate to input")
        else:
            checks["coherent_with_input"] = True

        # Score: each failed check costs points
        weights = {
            "minimum_length":        30,
            "no_rejection_phrases":  20,
            "no_sensitive_data":     25,
            "has_meaningful_content":15,
            "coherent_with_input":   10,
        }
        score = sum(w for k, w in weights.items() if checks.get(k, False))

        # Hard rules — these always reject regardless of score
        hard_fail = (
            not checks["no_sensitive_data"] or
            not checks["minimum_length"] or
            not checks["coherent_with_input"]
        )

        approved = not hard_fail and score >= 60
        reason = "; ".join(reasons) if reasons else "All checks passed"

        return ValidationResult(
            approved=approved,
            reason=reason,
            score=score,
            checks=checks,
        )
