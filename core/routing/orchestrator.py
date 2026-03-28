# ========================================================================
# EVE Orchestrator — Clean Build
# ========================================================================
# Thin routing layer. Delegates to AgentRegistry.
# No direct agent imports. No blocking I/O at init.
# ========================================================================

from EVE.core.routing.agent_registry import AgentRegistry
from EVE.core.audit.execution_ledger import ExecutionLedger
from EVE.core.policy.policy_engine import PolicyEngine, PolicyViolation
from EVE.core.cas import emit, CASEvent, Chain, Severity


class Orchestrator:
    """
    Routes analyzed intents to the correct agent.

    Responsibilities:
    - Receive (intent_type, intent_value) from IntentAnalyzer
    - Delegate to appropriate agent via AgentRegistry
    - Emit CAS signals on success/failure
    - Return structured result

    Not responsible for:
    - Parsing user input (IntentAnalyzer)
    - Building agents (AgentRegistry)
    - LLM calls (EscalationEngine)
    - Policy enforcement (PolicyEngine)
    """

    def __init__(self, config: dict = None):
        self._config = config or {}
        self.registry = AgentRegistry(config=self._config)
        self.ledger   = ExecutionLedger()
        self.policy   = PolicyEngine(ledger=self.ledger)
        emit(
            event=CASEvent.COMPONENT_READY,
            chain=Chain.SYSTEM,
            emitter="orchestrator",
            severity=Severity.INFO,
            details={"component": "Orchestrator", "version": "2.0-clean"}
        )
        print("[Orchestrator] Ready")

    def dispatch(self, intent_type: str, intent_value: str) -> dict:
        """
        Dispatch intent to correct handler.

        Returns:
            dict with 'result', 'ok', 'intent'
        """
        # Record incoming request
        self.ledger.record(
            action=f"dispatch.{intent_type}",
            actor="orchestrator",
            payload={"intent": intent_type, "input_preview": intent_value[:120]},
            status="received",
        )

        try:
            # --- System intents (no agent needed) ---
            if intent_type == "help":
                return self._help()

            if intent_type == "status":
                return self._status()

            if intent_type in ("switch_claude", "switch_qwen"):
                mode = intent_type.split('_')[1]
                self.ledger.record(
                    action="mode.switch",
                    actor="orchestrator",
                    payload={"mode": mode},
                    status="ok",
                )
                return {"result": f"Switched to: {mode}", "ok": True}

            # --- LLM intents → PolicyEngine → EscalationEngine ---
            if intent_type in ("chat", "claude", "explain",
                               "patch", "retrieval"):

                # Policy gate — runs before any LLM call
                try:
                    self.policy.gate(
                        "llm_call",
                        context={"intent_type": intent_type, "intent_value": intent_value}
                    )
                except PolicyViolation as pv:
                    return {"result": f"[POLICY DENIED] {pv.reason}", "ok": False, "policy": pv.action}

                agent = self.registry.get("escalation")
                if agent is None:
                    self.ledger.record(
                        action=f"dispatch.{intent_type}",
                        actor="orchestrator",
                        payload={"intent": intent_type},
                        status="error",
                        notes="EscalationEngine not available",
                    )
                    return {"result": "EscalationEngine not available", "ok": False}

                # claude: prefix forces Claude API directly
                if intent_type == "claude":
                    result = agent.ask_claude(intent_value)
                else:
                    result = agent.ask(intent_value)

                self.ledger.record(
                    action=f"escalation.{result.get('tier', 'unknown')}",
                    actor="escalation_engine",
                    payload={
                        "intent":   intent_type,
                        "model":    result.get("model"),
                        "tier":     result.get("tier"),
                        "path":     result.get("escalation_path"),
                        "ok":       result.get("ok"),
                    },
                    status="ok" if result.get("ok") else "error",
                )

                emit(
                    event=CASEvent.CHAIN_OK,
                    chain=Chain.TRINITY,
                    emitter="orchestrator",
                    severity=Severity.INFO,
                    details={"intent": intent_type, "tier": result.get("tier")}
                )
                return {"result": result, "ok": True, "intent": intent_type}

            # --- review: CodeReviewAgent → TaskPlannerAgent (if issues) → ValidatorAgent ---
            if intent_type == "analyze":
                code_agent = self.registry.get("code_review")
                planner    = self.registry.get("task_planner")
                validator  = self.registry.get("validator")

                # Step 1: Review
                review    = code_agent.run(intent_value)
                formatted = code_agent.format(review)

                # Step 2: If issues found — TaskPlanner generates a fix plan
                fix_plan_text = ""
                if review.issues:
                    errors   = [i for i in review.issues if i.severity == "error"]
                    warnings = [i for i in review.issues if i.severity == "warning"]

                    # Build a fix task description from actual findings
                    if errors:
                        fix_task = f"fix security errors in code: {', '.join(i.message for i in errors[:3])}"
                    else:
                        fix_task = f"fix code quality issues: {', '.join(i.message for i in warnings[:3])}"

                    fix_plan = planner.run(fix_task)
                    fix_plan_text = "\n" + fix_plan.format()

                # Step 3: Validate combined output
                combined  = formatted + fix_plan_text
                validation = validator.run(combined, context=intent_value)

                self.ledger.record(
                    action="code_review",
                    actor="code_review_agent",
                    payload={"score": review.score, "issues": len(review.issues), "verdict": review.verdict()},
                    status="ok",
                )
                if fix_plan_text:
                    self.ledger.record(
                        action="task_plan.fix",
                        actor="task_planner_agent",
                        payload={"triggered_by": "code_review", "issues": len(review.issues)},
                        status="ok",
                    )
                self.ledger.record(
                    action="validation",
                    actor="validator_agent",
                    payload={"approved": validation.approved, "score": validation.score},
                    status="ok" if validation.approved else "denied",
                )

                return {
                    "ok": True,
                    "intent": "analyze",
                    "result": combined + "\n\n" + validation.format(),
                }

            # --- plan: TaskPlannerAgent → EscalationEngine → ValidatorAgent ---
            if intent_type == "build":
                planner   = self.registry.get("task_planner")
                escalation = self.registry.get("escalation")
                validator  = self.registry.get("validator")

                plan = planner.run(intent_value, use_llm=escalation)
                plan_text = plan.format()

                validation = validator.run(plan_text, context=intent_value)

                self.ledger.record(
                    action="task_plan",
                    actor="task_planner_agent",
                    payload={"complexity": plan.complexity, "steps": len(plan.steps)},
                    status="ok",
                )

                return {
                    "ok": True,
                    "intent": "build",
                    "result": plan_text + "\n\n" + validation.format(),
                }

            # --- Unknown → fallback to EscalationEngine ---
            agent = self.registry.get("escalation")
            if agent:
                result = agent.ask(intent_value)
                self.ledger.record(
                    action="dispatch.fallback",
                    actor="orchestrator",
                    payload={"intent": intent_type, "model": result.get("model")},
                    status="ok",
                )
                return {"result": result, "ok": True, "intent": "fallback"}

            return {"result": f"No handler for: {intent_type}", "ok": False}

        except Exception as e:
            self.ledger.record(
                action=f"dispatch.{intent_type}",
                actor="orchestrator",
                payload={"intent": intent_type},
                status="error",
                notes=str(e),
            )
            emit(
                event=CASEvent.CHAIN_BREAK,
                chain=Chain.SYSTEM,
                emitter="orchestrator",
                severity=Severity.WARNING,
                details={"error": str(e), "intent": intent_type}
            )
            return {"result": f"Error: {e}", "ok": False}

    def _help(self) -> dict:
        return {"ok": True, "result": """
EVE Terminal — Commands
=======================
  <question>         Route to EscalationEngine
  claude: <text>     Force Claude API
  hq <text>          Retrieval query
  status             System status
  help / ?           This help
  exit / quit        Exit
"""}

    def _status(self) -> dict:
        recent = self.ledger.recent(n=3)
        return {"ok": True, "result": {
            "component":      "Orchestrator",
            "version":        "2.0-clean",
            "agents_loaded":  self.registry.registered(),
            "policy_actions": list(self.policy._policies.keys()),
            "ledger":         f"{self.ledger.store_path}",
            "recent_entries": [
                {"action": e.get("action"), "status": e.get("status"), "ts": e.get("timestamp", "")[:19]}
                for e in recent
            ],
        }}
