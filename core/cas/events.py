# ========================================================================
# CAS EVENTS — Canonical Event Types
# ========================================================================
# STATUS: LOCKED (Clean Build v1.0.0)
# ========================================================================

from enum import Enum


class CASEvent(Enum):
    """Canonical CAS event types. LOCKED."""
    
    # Chain health
    CHAIN_OK = "CHAIN_OK"
    CHAIN_BREAK = "CHAIN_BREAK"
    CHAIN_DEGRADED = "CHAIN_DEGRADED"
    CHAIN_WARNING = "CHAIN_WARNING"
    INVARIANT_VIOLATION = "INVARIANT_VIOLATION"
    
    # Memory/storage
    MEMORY_GAP = "MEMORY_GAP"
    WITNESS_STORED = "WITNESS_STORED"
    EVIDENCE_SEALED = "EVIDENCE_SEALED"
    
    # Component sync
    UNSYNCED_COMPONENT = "UNSYNCED_COMPONENT"
    COMPONENT_READY = "COMPONENT_READY"
    
    # Trinity operations
    TRINITY_ESCALATION = "TRINITY_ESCALATION"
    TRINITY_COMPLETE = "TRINITY_COMPLETE"
    
    # Governance
    POLICY_CHECK = "POLICY_CHECK"
    POLICY_VIOLATION = "POLICY_VIOLATION"
    DECISION_LOGGED = "DECISION_LOGGED"
    
    # Gates
    GATE_BLOCKED = "GATE_BLOCKED"
    GATE_PASSED = "GATE_PASSED"
    
    # Factory
    FACTORY_OUTPUT = "FACTORY_OUTPUT"
    
    # Audit & System
    AUDIT_EVENT = "AUDIT_EVENT"
    SYSTEM_HEARTBEAT = "SYSTEM_HEARTBEAT"


class Chain(Enum):
    """Known chains in EVE."""
    
    TRINITY = "TRINITY"
    WITNESS = "WITNESS"
    GOVERNANCE = "GOVERNANCE"
    COMPLIEDOCS = "COMPLIEDOCS"
    FACTORY = "FACTORY"
    TRADING = "TRADING"
    SYSTEM = "SYSTEM"
    STARTUP = "STARTUP"
    GLOBAL = "GLOBAL"


class Severity(Enum):
    """Signal severity levels."""
    
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


# Event categories
HEALTHY_EVENTS = {
    CASEvent.CHAIN_OK, CASEvent.COMPONENT_READY, CASEvent.TRINITY_COMPLETE,
    CASEvent.WITNESS_STORED, CASEvent.EVIDENCE_SEALED, CASEvent.FACTORY_OUTPUT,
    CASEvent.GATE_PASSED, CASEvent.SYSTEM_HEARTBEAT,
}

PROBLEM_EVENTS = {
    CASEvent.CHAIN_BREAK, CASEvent.CHAIN_DEGRADED, CASEvent.CHAIN_WARNING,
    CASEvent.MEMORY_GAP, CASEvent.UNSYNCED_COMPONENT, CASEvent.GATE_BLOCKED,
}

CRITICAL_EVENTS = {CASEvent.INVARIANT_VIOLATION, CASEvent.POLICY_VIOLATION}
INFO_EVENTS = {CASEvent.TRINITY_ESCALATION, CASEvent.POLICY_CHECK, CASEvent.DECISION_LOGGED, CASEvent.AUDIT_EVENT}
