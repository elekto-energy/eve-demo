# ========================================================================
# EVE Agent Registry — Clean Build
# ========================================================================
# Lazy-loads agents on first use. No circular imports.
# ========================================================================


class AgentRegistry:
    """
    Central registry for all EVE agents.
    Agents are imported and instantiated on first use only.
    """

    def __init__(self, llm_router=None):
        self._agents = {}
        self._llm_router = llm_router

    def get(self, name: str):
        """Get agent by name, instantiating on first call."""
        if name not in self._agents:
            agent = self._build(name)
            if agent is not None:
                self._agents[name] = agent
        return self._agents.get(name)

    def _build(self, name: str):
        """Build agent instance. Import happens here — lazy."""
        try:
            if name == "llm":
                from EVE.core.trinity.llm_router import LLMRouter
                return LLMRouter()

            # Add more agents here as needed:
            # if name == "code_review":
            #     from EVE.core.agents.code_review import CodeReviewAgent
            #     return CodeReviewAgent()

            print(f"[REGISTRY] Unknown agent: {name}")
            return None

        except Exception as e:
            print(f"[REGISTRY] Failed to build agent '{name}': {e}")
            return None

    def list(self):
        """List registered (instantiated) agents."""
        return list(self._agents.keys())
