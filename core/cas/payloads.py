# ========================================================================
# CAS PAYLOADS — Signal Schema & Contracts
# ========================================================================
# STATUS: LOCKED (Clean Build v1.0.0)
# ========================================================================

from dataclasses import dataclass, field
from typing import Optional, Dict, Any

from .events import CASEvent, Chain, Severity


@dataclass
class CASSignal:
    """Canonical CAS signal structure."""
    
    signal_id: str
    event: CASEvent
    chain: Chain
    emitter: str
    severity: Severity
    timestamp: str
    reason: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    notes: str = ""
    session_id: Optional[str] = None
    correlation_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "signal_id": self.signal_id,
            "event": self.event.value,
            "chain": self.chain.value,
            "emitter": self.emitter,
            "severity": self.severity.value,
            "timestamp": self.timestamp,
            "reason": self.reason,
            "details": self.details,
            "notes": self.notes,
            "session_id": self.session_id,
            "correlation_id": self.correlation_id,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CASSignal":
        """Create from dictionary. Handles both old and new signal formats."""
        event_value = data.get("event") or data.get("signal_type")
        try:
            event = CASEvent(event_value)
        except ValueError:
            event = CASEvent.CHAIN_OK
        
        chain_value = data.get("chain", "SYSTEM")
        try:
            chain = Chain(chain_value)
        except ValueError:
            chain = Chain.SYSTEM
        
        severity_value = data.get("severity", "INFO")
        try:
            severity = Severity(severity_value)
        except ValueError:
            severity = Severity.INFO
        
        return cls(
            signal_id=data.get("signal_id", ""),
            event=event,
            chain=chain,
            emitter=data.get("emitter", "unknown"),
            severity=severity,
            timestamp=data.get("timestamp", ""),
            reason=data.get("reason", ""),
            details=data.get("details", {}),
            notes=data.get("notes", ""),
            session_id=data.get("session_id"),
            correlation_id=data.get("correlation_id"),
        )


def validate_signal(signal: CASSignal) -> bool:
    """Validate that a signal conforms to the schema."""
    if not signal.signal_id or not signal.signal_id.startswith("SIGNAL-"):
        raise ValueError(f"Invalid signal_id: {signal.signal_id}")
    if not isinstance(signal.event, CASEvent):
        raise ValueError(f"Invalid event: {signal.event}")
    if not isinstance(signal.chain, Chain):
        raise ValueError(f"Invalid chain: {signal.chain}")
    if not signal.emitter:
        raise ValueError("emitter is required")
    if not isinstance(signal.severity, Severity):
        raise ValueError(f"Invalid severity: {signal.severity}")
    return True
