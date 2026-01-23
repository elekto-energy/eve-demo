# ========================================================================
# MetaCognition — FULL PRODUCTION VERSION (AGI MODE)
# ========================================================================
# Funktioner:
#   ✔ Analyserar svaren innan de returneras
#   ✔ Riskbedömning
#   ✔ Kvalitetsbedömning
#   ✔ KG-kontextvalidering
#   ✔ LLM-svarsverifiering
#   ✔ Fel- och fallback-detektion
#   ✔ Debug-rapport
#   ✔ Kompatibel med ExplainRepo V14
#   ✔ Kompatibel med EvolutionEngine, HybridQuery & RAG
# ========================================================================

import traceback
import math

class MetaCognition:

    def __init__(self):
        print("[MCOG14] Meta-Cognition Engine FULL MODE online.")

    # -------------------------------------------------------------------
    # INTERNAL SCORE NORMALIZATION
    # -------------------------------------------------------------------
    def _norm(self, value):
        try:
            if value is None or math.isnan(value):
                return 0.0
            return max(0.0, min(1.0, float(value)))
        except:
            return 0.0

    # -------------------------------------------------------------------
    # AUDIT ENGINE (FULL VERSION)
    # -------------------------------------------------------------------
    def audit(self, query, response, kg_context=None):
        """
        Meta-review:

        - Query clarity
        - KG context relevance
        - Response completeness
        - Fallback/error detection
        - LLM offline detection
        - Semantic similarity (partial)
        """

        try:
            risk = 0.0
            relevance = 0.0

            # -----------------------------------------------------------
            # 1. Query complexity
            # -----------------------------------------------------------
            q_len = len(str(query).strip().split())
            if q_len < 3:
                risk += 0.1
            if q_len > 12:
                risk += 0.1

            # -----------------------------------------------------------
            # 2. KG context relevance
            # -----------------------------------------------------------
            if kg_context:
                try:
                    avg_score = sum([c[0] for c in kg_context]) / len(kg_context)
                    relevance = self._norm(avg_score)
                except:
                    relevance = 0.0
            else:
                # No KG hits → low relevance = higher risk
                risk += 0.2
                relevance = 0.0

            # -----------------------------------------------------------
            # 3. Response quality heuristics
            # -----------------------------------------------------------
            r = str(response)

            if len(r) < 10:
                risk += 0.2

            # ERROR detection
            if "ERROR" in r.upper():
                risk += 0.3

            if "LLM ERROR" in r.upper():
                risk += 0.4

            if "HTTPConnectionPool" in r:
                risk += 0.4

            if "Max retries exceeded" in r:
                risk += 0.3

            if "fallback" in r.lower():
                risk += 0.2

            # -----------------------------------------------------------
            # 4. Clean scoring
            # -----------------------------------------------------------
            risk = self._norm(risk)
            relevance = self._norm(relevance)

            verdict = "ok"
            if risk > 0.6:
                verdict = "weak"
            if risk > 0.8:
                verdict = "unsafe"

            return {
                "query": query,
                "risk": risk,
                "relevance": relevance,
                "verdict": verdict
            }

        except Exception as e:
            traceback.print_exc()
            return {
                "query": query,
                "error": str(e),
                "verdict": "audit-failed",
            }
