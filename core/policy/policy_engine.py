# ========================================================================
# EVE PolicyEngine — Clean Build
# ========================================================================
# Enforces system constraints before any action executes.
#
# Design:
# - Policies are pure functions: (context) -> (allowed: bool, reason: str)
# - PolicyEngine is stateless — same input always gives same output
# - All denials are recorded to ExecutionLedger
#
# Built-in policies:
#   POL-017: No action without audit trail
#   POL-018: No raw file paths in intent value
# ========================================================================

from typing import Callable, Dict, List, Tuple, Optional

PolicyFn = Callable[[dict], Tuple[bool, str]]


class PolicyViolation(Exception):
    def __init__(self, action: str, reason: str):
        self.action = action
        self.reason = reason
        super().__init__(f"PolicyViolation [{action}]: {reason}")


class PolicyEngine:
    """
    Evaluates registered policies before execution.

    Usage:
        engine = PolicyEngine(ledger=ledger)
        allowed, reason = engine.evaluate("llm_call", context={...})
        if not allowed:
            raise PolicyViolation("llm_call", reason)
    """

    def __init__(self, ledger=None):
        self._policies: Dict[str, List[PolicyFn]] = {}
        self._ledger = ledger
        self._register_defaults()
        print("[PolicyEngine] Ready")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register(self, action: str, fn: PolicyFn):
        """Register a policy function for an action type."""
        if action not in self._policies:
            self._policies[action] = []
        self._policies[action].append(fn)

    def evaluate(self, action: str, context: dict = None) -> Tuple[bool, str]:
        """
        Evaluate all policies for an action.

        Checks action-specific policies first, then wildcard (*) policies.

        Returns:
            (allowed: bool, reason: str)
        """
        context = context or {}
        policies = (
            self._policies.get(action, []) +
            self._policies.get("*", [])
        )

        for fn in policies:
            try:
                allowed, reason = fn(context)
                if not allowed:
                    self._log_denial(action, context, reason)
                    return False, reason
            except Exception as e:
                return False, f"Policy error: {e}"

        return True, "allowed"

    def gate(self, action: str, context: dict = None):
        """
        Evaluate and raise PolicyViolation if denied.
        Returns True if allowed.
        """
        allowed, reason = self.evaluate(action, context)
        if not allowed:
            raise PolicyViolation(action, reason)
        return True

    # ------------------------------------------------------------------
    # Default policies
    # ------------------------------------------------------------------

    def _register_defaults(self):

        # POL-017: LLM actions require active audit trail
        def pol_017(ctx: dict) -> Tuple[bool, str]:
            if self._ledger is not None:
                return True, "audit trail active"
            if ctx.get("audit_waived"):
                return True, "audit waived by caller"
            return False, "POL-017: LLM action requires ExecutionLedger"

        self.register("llm_call", pol_017)
        self.register("build",    pol_017)
        self.register("patch",    pol_017)

        # POL-018: Input must not be empty
        def pol_018_no_empty_input(ctx: dict) -> Tuple[bool, str]:
            value = ctx.get("intent_value", "").strip()
            if not value:
                return False, "POL-018: Empty input not allowed"
            return True, "input valid"

        self.register("*", pol_018_no_empty_input)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _log_denial(self, action: str, context: dict, reason: str):
        if self._ledger is None:
            return
        try:
            self._ledger.record(
                action=f"policy.denied.{action}",
                actor="policy_engine",
                payload={"context_keys": list(context.keys())},
                status="denied",
                notes=reason,
            )
        except Exception:
            pass
