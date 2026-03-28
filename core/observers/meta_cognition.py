# ========================================================================
# MetaCognition — OBSERVER ENGINE
# ========================================================================
# STATUS: ACTIVE (LOCKED 2026-01-25)
#
# CLASSIFICATION: OBSERVER
#   - Reads and analyzes responses
#   - Does NOT generate content
#   - Does NOT make decisions
#   - POL-017 COMPLIANT
# ========================================================================

import traceback
import math
import sys
from pathlib import Path

# CAS Integration
try:
    from core.cas import emit, CASEvent, Chain, Severity
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False


class MetaCognition:

    def __init__(self):
        print("[MCOG] Meta-Cognition Engine online.")
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.COMPONENT_READY,
                chain=Chain.SYSTEM,
                emitter="meta_cognition",
                severity=Severity.INFO,
                details={"component": "MetaCognition", "mode": "observer"}
            )
            print("[MCOG] CAS connected ✅")

    def _norm(self, value):
        try:
            if value is None or math.isnan(value):
                return 0.0
            return max(0.0, min(1.0, float(value)))
        except:
            return 0.0

    def audit(self, query, response, kg_context=None):
        """
        Meta-review:
        - Query clarity
        - KG context relevance
        - Response completeness
        - Fallback/error detection
        """
        try:
            risk = 0.0
            relevance = 0.0

            # Query complexity
            q_len = len(str(query).strip().split())
            if q_len < 3:
                risk += 0.1
            if q_len > 12:
                risk += 0.1

            # KG context relevance
            if kg_context:
                try:
                    avg_score = sum([c[0] for c in kg_context]) / len(kg_context)
                    relevance = self._norm(avg_score)
                except:
                    relevance = 0.0
            else:
                risk += 0.2
                relevance = 0.0

            # Response quality heuristics
            r = str(response)
            if len(r) < 10:
                risk += 0.2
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

            # Clean scoring
            risk = self._norm(risk)
            relevance = self._norm(relevance)

            verdict = "ok"
            if risk > 0.6:
                verdict = "weak"
            if risk > 0.8:
                verdict = "unsafe"

            result = {
                "query": query,
                "risk": risk,
                "relevance": relevance,
                "verdict": verdict
            }
            
            if CAS_AVAILABLE:
                emit(
                    event=CASEvent.CHAIN_OK,
                    chain=Chain.SYSTEM,
                    emitter="meta_cognition",
                    severity=Severity.INFO if verdict == "ok" else Severity.WARNING,
                    details={
                        "operation": "audit",
                        "verdict": verdict,
                        "risk": risk,
                        "relevance": relevance
                    }
                )
            
            return result

        except Exception as e:
            traceback.print_exc()
            
            if CAS_AVAILABLE:
                emit(
                    event=CASEvent.CHAIN_BREAK,
                    chain=Chain.SYSTEM,
                    emitter="meta_cognition",
                    severity=Severity.WARNING,
                    details={"operation": "audit", "error": str(e)}
                )
            
            return {
                "query": query,
                "error": str(e),
                "verdict": "audit-failed",
            }
