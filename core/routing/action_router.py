# ========================================================================
# EVE Action Router — Clean Build
# ========================================================================
# Thin orchestrator. Routes intents to agents via registry.
# No direct agent imports. No blocking I/O.
# ========================================================================

from EVE.core.routing.registry import AgentRegistry
from EVE.core.cas import emit, CASEvent, Chain, Severity


class ActionRouter:
    """
    Routes parsed intents to the correct agent.

    Design:
    - Knows WHAT agents exist (via registry)
    - Does NOT know HOW they are built
    - All heavy imports deferred to registry
    """

    def __init__(self, llm_router=None):
        self.registry = AgentRegistry(llm_router=llm_router)
        emit(
            event=CASEvent.COMPONENT_READY,
            chain=Chain.SYSTEM,
            emitter="action_router",
            severity=Severity.INFO,
            details={"component": "ActionRouter", "version": "clean"}
        )
        print("[ROUTER] ActionRouter ready")

    def route(self, intent_type: str, intent_value: str) -> dict:
        """
        Route intent to correct handler.

        Returns:
            dict with 'result' and metadata
        """
        try:
            # System commands — handled directly, no agent needed
            if intent_type == "help":
                return self._help()

            if intent_type == "status":
                return self._status()

            if intent_type in ("switch_claude", "switch_qwen"):
                return {"result": f"Mode: {intent_type}", "ok": True}

            # LLM routing — claude / chat / explain / build / patch
            if intent_type in ("claude", "chat", "explain", "build", "patch", "analyze", "hybrid_query"):
                agent = self.registry.get("llm")
                if agent is None:
                    return {"result": "LLM agent not available", "ok": False}
                result = agent.trinity_ask(intent_value)
                emit(
                    event=CASEvent.CHAIN_OK,
                    chain=Chain.TRINITY,
                    emitter="action_router",
                    severity=Severity.INFO,
                    details={"intent": intent_type}
                )
                return {"result": result, "ok": True, "intent": intent_type}

            # Unknown intent — fallback to LLM
            agent = self.registry.get("llm")
            if agent:
                result = agent.trinity_ask(intent_value)
                return {"result": result, "ok": True, "intent": "fallback"}

            return {"result": f"No handler for intent: {intent_type}", "ok": False}

        except Exception as e:
            emit(
                event=CASEvent.CHAIN_BREAK,
                chain=Chain.SYSTEM,
                emitter="action_router",
                severity=Severity.WARNING,
                details={"error": str(e), "intent": intent_type}
            )
            return {"result": f"Error: {e}", "ok": False}

    def _help(self) -> dict:
        return {
            "ok": True,
            "result": """
EVE Terminal — Commands
=======================
  <question>        Ask anything (routes to LLM)
  claude: <text>    Force Claude API
  hq <text>         Hybrid query
  status            System status
  help / ?          This help
  exit / quit       Exit
"""
        }

    def _status(self) -> dict:
        return {
            "ok": True,
            "result": {
                "router": "ActionRouter",
                "version": "clean",
                "agents_loaded": self.registry.list(),
            }
        }
