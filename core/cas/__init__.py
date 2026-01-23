# ========================================================================
# EVE CAS Module — Chain Awareness Signals
# ========================================================================
# STATUS: CANONICAL (Clean Build)
# ========================================================================

from .events import CASEvent, Chain, Severity
from .payloads import CASSignal
from .emitter import (
    emit,
    emit_chain_ok,
    emit_chain_break,
    emit_chain_degraded,
    emit_chain_warning,
    emit_trinity_escalation,
    emit_factory_output,
    emit_evidence_sealed,
    emit_decision_logged,
    emit_gate_blocked,
    emit_gate_passed,
    emit_audit_event,
    emit_system_heartbeat,
)

__all__ = [
    # Core types
    "CASEvent",
    "Chain", 
    "Severity",
    "CASSignal",
    # Emit functions
    "emit",
    "emit_chain_ok",
    "emit_chain_break",
    "emit_chain_degraded",
    "emit_chain_warning",
    "emit_trinity_escalation",
    "emit_factory_output",
    "emit_evidence_sealed",
    "emit_decision_logged",
    "emit_gate_blocked",
    "emit_gate_passed",
    "emit_audit_event",
    "emit_system_heartbeat",
]
