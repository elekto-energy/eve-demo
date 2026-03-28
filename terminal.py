# ========================================================================
# EVE Terminal — Clean Build v2.0
# ========================================================================
# Boot time: < 1 second.
# Architecture: IntentAnalyzer → Orchestrator → EscalationEngine
# ========================================================================

import sys
import os
import json as _json

# Make EVE importable from D:\
_eve_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _eve_root not in sys.path:
    sys.path.insert(0, _eve_root)

from EVE.core.routing.intent_analyzer import IntentAnalyzer
from EVE.core.routing.orchestrator import Orchestrator


class EVETerminal:

    VERSION = "2.0.0-clean"

    def __init__(self):
        print(f"[EVE] Initializing v{self.VERSION}...")
        self.analyzer   = IntentAnalyzer()
        self.orchestrator = Orchestrator()
        print("[EVE] Ready.\n")

    def start(self):
        print("=" * 54)
        print("     EVE — Evidence & Verification Engine")
        print(f"     v{self.VERSION}")
        print("=" * 54)
        print("Type 'help' for commands, 'exit' to quit.\n")

        while True:
            try:
                raw = input("eve> ").strip()

                if not raw:
                    continue

                intent_type, intent_value = self.analyzer.analyze(raw)

                if intent_type == "exit":
                    print("Goodbye.")
                    break

                # trace mode toggle
                if raw.lower() == "trace on":
                    agent = self.orchestrator.registry.get("escalation")
                    if agent:
                        agent.enable_trace()
                    continue
                if raw.lower() == "trace off":
                    agent = self.orchestrator.registry.get("escalation")
                    if agent:
                        agent.disable_trace()
                    continue
                if raw.lower() == "trace":
                    agent = self.orchestrator.registry.get("escalation")
                    if agent:
                        print(_json.dumps(agent.get_trace(), indent=2))
                    else:
                        print("[trace] EscalationEngine not yet loaded")
                    continue

                result = self.orchestrator.dispatch(intent_type, intent_value)

                output = result.get("result", "")
                if isinstance(output, str):
                    print(f"\n{output}\n")
                else:
                    print(f"\n{_json.dumps(output, indent=2, ensure_ascii=False)}\n")

            except KeyboardInterrupt:
                print("\nGoodbye.")
                break
            except Exception as e:
                print(f"[ERROR] {e}")


if __name__ == "__main__":
    EVETerminal().start()
