# ======================================================================
# ReflexionEngine — Mode B (Safe Self-Reflection)
# ======================================================================
# STATUS: ACTIVE (LOCKED 2026-01-25)
#
# CLASSIFICATION: OBSERVER
#   - Logs command history (append-only)
#   - Pattern matching with HARDCODED suggestions
#   - Does NOT generate text via LLM
#   - Does NOT auto-patch anything
#   - POL-017 COMPLIANT
# ======================================================================

import time
import traceback
import sys
from pathlib import Path

# CAS Integration
try:
    from core.cas import emit, CASEvent, Chain, Severity
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False


class ReflexionEngine:

    def __init__(self):
        self.history = []
        self.suggestions = []
        self.last_suggestion_time = 0
        self.min_interval = 30
        print("[REFLEXION] ReflexionEngine Mode B activated.")
        
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.COMPONENT_READY,
                chain=Chain.SYSTEM,
                emitter="reflexion_engine",
                severity=Severity.INFO,
                details={"component": "ReflexionEngine", "mode": "observer"}
            )
            print("[REFLEXION] CAS connected ✅")

    def observe(self, intent, value, output):
        """Append-only command logging and pattern analysis."""
        try:
            entry = {
                "intent": intent,
                "value": value,
                "output": output,
                "t": time.time()
            }

            self.history.append(entry)
            if len(self.history) > 50:
                self.history.pop(0)

            if CAS_AVAILABLE:
                emit(
                    event=CASEvent.CHAIN_OK,
                    chain=Chain.SYSTEM,
                    emitter="reflexion_engine",
                    severity=Severity.INFO,
                    details={
                        "operation": "observe",
                        "intent": intent,
                        "history_size": len(self.history)
                    }
                )

            self._analyze()

        except Exception as e:
            print("[REFLEXION] Observation error:", e)
            traceback.print_exc()
            
            if CAS_AVAILABLE:
                emit(
                    event=CASEvent.CHAIN_BREAK,
                    chain=Chain.SYSTEM,
                    emitter="reflexion_engine",
                    severity=Severity.WARNING,
                    details={"operation": "observe", "error": str(e)}
                )

    def _analyze(self):
        """Pattern detection with hardcoded suggestions."""
        now = time.time()
        if now - self.last_suggestion_time < self.min_interval:
            return

        if len(self.history) < 4:
            return

        last_cmds = [h["intent"] for h in self.history[-4:]]

        # Pattern 1: Repetitive AutoLearn
        if last_cmds.count("auto_learn_folder") >= 3:
            self._add_suggestion(
                "Du lär många repos i följd. "
                "Din AutoLearn-pipeline kan optimeras med ett batch-kommando."
            )

        # Pattern 2: Many UI commands
        if any("ui" in c for c in last_cmds):
            if last_cmds.count("ui") + last_cmds.count("build_ui") >= 3:
                self._add_suggestion(
                    "Du bygger mycket UI. Vill du aktivera UI Context Mode?"
                )

        # Pattern 3: Many HQ queries
        if last_cmds.count("hq") >= 3:
            self._add_suggestion(
                "Du använder Hybrid Query intensivt. "
                "Jag kan förstärka SEM-indexet för snabbare svar."
            )

        # Pattern 4: Repeated errors
        if any("error" in str(h["output"]).lower() for h in self.history[-3:]):
            self._add_suggestion(
                "Jag upptäckte återkommande errors. "
                "Vill du att jag kör en systemdiagnos?"
            )

    def _add_suggestion(self, text):
        self.suggestions.append({
            "id": len(self.suggestions) + 1,
            "text": text,
            "time": time.time()
        })
        self.last_suggestion_time = time.time()
        print(f"[REFLEXION] Ny rekommendation tillgänglig (#{len(self.suggestions)})")

    def status(self):
        return {
            "pending_suggestions": len(self.suggestions),
            "last_5": self.suggestions[-5:]
        }

    def show(self):
        return self.suggestions[-10:]

    def consume(self, suggestion_id):
        for s in self.suggestions:
            if s["id"] == suggestion_id:
                return {"status": "accepted", "suggestion": s["text"]}
        return {"error": "Unknown suggestion ID."}
