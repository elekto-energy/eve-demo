# ========================================================================
# CAS EMITTER — The ONLY Allowed Way to Emit Signals
# ========================================================================
# STATUS: CANONICAL (Clean Build)
# 
# All CAS signals MUST go through this module.
# Direct writes to witness_store/system_signals are PROHIBITED.
# ========================================================================

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Union
from threading import Lock

from .events import CASEvent, Chain, Severity
from .payloads import CASSignal, validate_signal


# ========================================================================
# CONFIGURATION
# ========================================================================

# Storage location - Use D:\EVE for clean build
SIGNAL_STORE = Path("D:/EVE/witness_store/system_signals")
SEQUENCE_FILE = SIGNAL_STORE / ".signal_sequence.json"

# Thread safety
_sequence_lock = Lock()


# ========================================================================
# SEQUENCE MANAGEMENT
# ========================================================================

def _get_next_sequence() -> str:
    """Get next signal sequence number. Thread-safe, handles date rollover."""
    with _sequence_lock:
        today = datetime.now().strftime("%Y%m%d")
        
        # Ensure directory exists
        SEQUENCE_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        # Read current sequence
        if SEQUENCE_FILE.exists():
            try:
                with open(SEQUENCE_FILE, "r") as f:
                    data = json.load(f)
            except:
                data = {"date": today, "sequence": 0}
        else:
            data = {"date": today, "sequence": 0}
        
        # Reset if new day
        if data.get("date") != today:
            data = {"date": today, "sequence": 0}
        
        # Increment
        data["sequence"] = data.get("sequence", 0) + 1
        sequence = data["sequence"]
        
        # Save
        with open(SEQUENCE_FILE, "w") as f:
            json.dump(data, f, indent=2)
        
        return f"SIGNAL-{today}-{sequence:06d}"


def _get_monthly_folder() -> Path:
    """Get current month's folder, creating if needed."""
    folder = SIGNAL_STORE / datetime.now().strftime("%Y-%m")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


# ========================================================================
# MAIN EMIT FUNCTION
# ========================================================================

def emit(
    event: CASEvent,
    chain: Chain,
    emitter: str,
    severity: Severity = Severity.INFO,
    reason: str = "",
    details: Optional[Dict[str, Any]] = None,
    notes: str = "",
    session_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> CASSignal:
    """
    Emit a CAS signal.
    
    This is the ONLY allowed way to create CAS signals.
    """
    # Generate signal ID
    signal_id = _get_next_sequence()
    
    # Create timestamp
    timestamp = datetime.now().isoformat()
    
    # Create signal
    signal = CASSignal(
        signal_id=signal_id,
        event=event,
        chain=chain,
        emitter=emitter,
        severity=severity,
        timestamp=timestamp,
        reason=reason,
        details=details or {},
        notes=notes,
        session_id=session_id,
        correlation_id=correlation_id,
    )
    
    # Validate
    validate_signal(signal)
    
    # Store
    _store_signal(signal)
    
    return signal


def _store_signal(signal: CASSignal) -> None:
    """Store signal to witness_store/system_signals."""
    folder = _get_monthly_folder()
    filepath = folder / f"{signal.signal_id}.json"
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(signal.to_dict(), f, indent=2, ensure_ascii=False)


# ========================================================================
# CONVENIENCE FUNCTIONS
# ========================================================================

def emit_chain_ok(
    chain: Chain,
    emitter: str,
    reason: str = "All invariants satisfied",
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit CHAIN_OK signal."""
    return emit(
        event=CASEvent.CHAIN_OK,
        chain=chain,
        emitter=emitter,
        severity=Severity.INFO,
        reason=reason,
        details=details,
    )


def emit_chain_break(
    chain: Chain,
    emitter: str,
    reason: str,
    details: Optional[Dict[str, Any]] = None,
    notes: str = "",
) -> CASSignal:
    """Emit CHAIN_BREAK signal."""
    return emit(
        event=CASEvent.CHAIN_BREAK,
        chain=chain,
        emitter=emitter,
        severity=Severity.WARNING,
        reason=reason,
        details=details,
        notes=notes,
    )


def emit_chain_degraded(
    chain: Chain,
    emitter: str,
    reason: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit CHAIN_DEGRADED signal."""
    return emit(
        event=CASEvent.CHAIN_DEGRADED,
        chain=chain,
        emitter=emitter,
        severity=Severity.WARNING,
        reason=reason,
        details=details,
    )


def emit_chain_warning(
    chain: Chain,
    emitter: str,
    reason: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit CHAIN_WARNING signal."""
    return emit(
        event=CASEvent.CHAIN_WARNING,
        chain=chain,
        emitter=emitter,
        severity=Severity.WARNING,
        reason=reason,
        details=details,
    )


def emit_trinity_escalation(
    emitter: str,
    from_model: str,
    to_model: str,
    reason: str,
    query_preview: str = "",
) -> CASSignal:
    """Emit TRINITY_ESCALATION signal."""
    return emit(
        event=CASEvent.TRINITY_ESCALATION,
        chain=Chain.TRINITY,
        emitter=emitter,
        severity=Severity.INFO,
        reason=reason,
        details={
            "from_model": from_model,
            "to_model": to_model,
            "query_preview": query_preview[:100] if query_preview else "",
        },
    )


def emit_factory_output(
    emitter: str,
    factory_type: str = "",
    template_id: str = "",
    output_type: str = "",
    details: Optional[Dict[str, Any]] = None,
    # Legacy parameters for backward compatibility
    factory: str = "",
    template: str = "",
) -> CASSignal:
    """
    Emit FACTORY_OUTPUT signal.
    
    Args:
        emitter: Component name
        factory_type: Type of factory (code, compliance, etc.)
        template_id: Template used
        output_type: Type of output generated
        details: Additional details
        
    Legacy args (backward compat):
        factory: Same as factory_type
        template: Same as template_id
    """
    # Handle legacy parameters
    actual_factory = factory_type or factory
    actual_template = template_id or template
    
    return emit(
        event=CASEvent.FACTORY_OUTPUT,
        chain=Chain.FACTORY,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"{actual_factory} produced {output_type}",
        details=details or {
            "factory_type": actual_factory,
            "template_id": actual_template,
            "output_type": output_type,
        },
    )


def emit_evidence_sealed(
    emitter: str,
    artifact_id: str,
    hash: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit EVIDENCE_SEALED signal."""
    return emit(
        event=CASEvent.EVIDENCE_SEALED,
        chain=Chain.WITNESS,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"Evidence sealed: {artifact_id}",
        details=details or {"artifact_id": artifact_id, "hash": hash},
    )


def emit_decision_logged(
    emitter: str,
    decision_id: str,
    decision_type: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit DECISION_LOGGED signal."""
    return emit(
        event=CASEvent.DECISION_LOGGED,
        chain=Chain.GOVERNANCE,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"Decision logged: {decision_id}",
        details=details or {"decision_id": decision_id, "decision_type": decision_type},
    )


def emit_gate_blocked(
    emitter: str,
    gate: str,
    reason: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit GATE_BLOCKED signal."""
    return emit(
        event=CASEvent.GATE_BLOCKED,
        chain=Chain.GOVERNANCE,
        emitter=emitter,
        severity=Severity.WARNING,
        reason=reason,
        details=details or {"gate": gate},
    )


def emit_gate_passed(
    emitter: str,
    gate: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit GATE_PASSED signal."""
    return emit(
        event=CASEvent.GATE_PASSED,
        chain=Chain.GOVERNANCE,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"Gate passed: {gate}",
        details=details or {"gate": gate},
    )


def emit_audit_event(
    emitter: str,
    audit_type: str,
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit AUDIT_EVENT signal."""
    return emit(
        event=CASEvent.AUDIT_EVENT,
        chain=Chain.GOVERNANCE,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"Audit: {audit_type}",
        details=details or {"audit_type": audit_type},
    )


def emit_system_heartbeat(
    emitter: str,
    status: str = "OK",
    details: Optional[Dict[str, Any]] = None,
) -> CASSignal:
    """Emit SYSTEM_HEARTBEAT signal."""
    return emit(
        event=CASEvent.SYSTEM_HEARTBEAT,
        chain=Chain.GLOBAL,
        emitter=emitter,
        severity=Severity.INFO,
        reason=f"Heartbeat: {status}",
        details=details or {"status": status},
    )


# ========================================================================
# QUERY FUNCTIONS (READ-ONLY)
# ========================================================================

def get_recent_signals(limit: int = 100) -> list:
    """Get most recent signals."""
    signals = []
    folder = _get_monthly_folder()
    files = sorted(folder.glob("SIGNAL-*.json"), reverse=True)[:limit]
    
    for filepath in files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                signals.append(CASSignal.from_dict(data))
        except:
            pass
    
    return signals
