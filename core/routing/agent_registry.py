# ========================================================================
# EVE Agent Registry — Clean Build
# ========================================================================
# Lazy-loads agents on first use. No circular imports.
# ========================================================================


class AgentRegistry:
    """
    Central registry for EVE agents.
    Agents are imported and instantiated on first use only (lazy).

    Usage:
        registry = AgentRegistry()
        agent = registry.get("escalation")
        result = agent.ask("what is EVE?")
    """

    def __init__(self, config: dict = None):
        self._agents = {}
        self._config = config or {}

    def get(self, name: str):
        """Return agent by name, building on first call."""
        if name not in self._agents:
            agent = self._build(name)
            if agent is not None:
                self._agents[name] = agent
        return self._agents.get(name)

    def _build(self, name: str):
        try:
            if name == "escalation":
                from EVE.core.escalation.escalation_engine import EscalationEngine
                return EscalationEngine(config=self._config.get("escalation", {}))

            if name == "code_review":
                from EVE.core.agents.code_review_agent import CodeReviewAgent
                return CodeReviewAgent()

            if name == "task_planner":
                from EVE.core.agents.task_planner_agent import TaskPlannerAgent
                return TaskPlannerAgent()

            if name == "validator":
                from EVE.core.agents.validator_agent import ValidatorAgent
                return ValidatorAgent()

            print(f"[AgentRegistry] Unknown agent: '{name}'")
            return None

        except Exception as e:
            print(f"[AgentRegistry] Failed to build '{name}': {e}")
            return None

    def registered(self) -> list:
        """List currently instantiated agents."""
        return list(self._agents.keys())
