# ═══════════════════════════════════════════════════════════════════════════════
# AIPE — READ-ONLY OBSERVER (EVE-GOVERNED)
# ═══════════════════════════════════════════════════════════════════════════════
# Version: 2.0.0
# Datum: 2026-01-22
# Status: ACTIVE
#
# DESIGN PRINCIPLES:
#   ✗ NO intent parsing (goes through intent_parser → Trinity)
#   ✗ NO LLM calls (all LLM must go through Trinity chain)
#   ✗ NO generated content (witness-mode: cite, don't create)
#   ✗ NO state mutation outside logging
#
#   ✓ OBSERVE events (append-only log)
#   ✓ REPORT status (read from log)
#   ✓ MIRROR context (display what PCE provides)
#   ✓ UI-SAFE payloads (deterministic, no AI)
#
# GOVERNANCE:
#   This component is classified as OBSERVER-CLASS.
#   See: queen/policies/POL-017_no_shadow_cognition.md
#
# REPLACES: ai_presence_engine.py (archived)
# ═══════════════════════════════════════════════════════════════════════════════

import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class AIPEState(Enum):
    """AIPE states — purely descriptive, no behavior attached."""
    IDLE = "idle"
    OBSERVING = "observing"
    REPORTING = "reporting"


@dataclass
class ObservedEvent:
    """Immutable record of an observed event."""
    timestamp: float
    event_type: str
    source: str
    payload: Dict[str, Any]
    
    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "datetime": datetime.fromtimestamp(self.timestamp).isoformat(),
            "event_type": self.event_type,
            "source": self.source,
            "payload": self.payload
        }


class AIPEngineV2:
    """
    EVE-GOVERNED READ-ONLY OBSERVER
    
    AIPE is a passive observation layer that:
    - Logs events (append-only)
    - Reports status (read-only)
    - Mirrors PCE context (no interpretation)
    
    AIPE does NOT:
    - Parse intents (that's intent_parser → Trinity)
    - Call LLMs (that's Trinity chain)
    - Generate text (witness-mode violation)
    - Make decisions (that's EVE Core)
    
    This follows EVE System Bible:
    "AI får FÖRESLÅ och UTMANA — aldrig BESLUTA"
    
    AIPE doesn't even suggest — it only observes.
    """
    
    VERSION = "2.0.0"
    MAX_LOG_SIZE = 1000  # Rolling buffer
    
    def __init__(self):
        self._log: List[ObservedEvent] = []
        self._state: AIPEState = AIPEState.IDLE
        self._context: Dict[str, Any] = {}
        self._enabled: bool = True
        
        self._log_event("system", "aipe", {"action": "initialized", "version": self.VERSION})
        print(f"[AIPE] READ-ONLY Observer initialized (v{self.VERSION})")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CORE: OBSERVE (append-only)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def observe(self, event_type: str, source: str, payload: Dict[str, Any] = None):
        """
        Observe and log an event. Append-only, no interpretation.
        
        Args:
            event_type: Category of event (e.g., "agent.output", "dna.alert")
            source: Origin of event (e.g., "ui_agent", "cas_monitor")
            payload: Event data (stored as-is, no processing)
        """
        if not self._enabled:
            return
        
        self._state = AIPEState.OBSERVING
        self._log_event(event_type, source, payload or {})
        self._state = AIPEState.IDLE
    
    def _log_event(self, event_type: str, source: str, payload: Dict[str, Any]):
        """Internal: append event to log with rolling buffer."""
        event = ObservedEvent(
            timestamp=time.time(),
            event_type=event_type,
            source=source,
            payload=payload
        )
        
        self._log.append(event)
        
        # Rolling buffer — remove oldest if over limit
        if len(self._log) > self.MAX_LOG_SIZE:
            self._log = self._log[-self.MAX_LOG_SIZE:]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CORE: REPORT (read-only)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current AIPE status. Pure read, no computation.
        
        Returns:
            Dict with state, event count, and context mirror.
        """
        self._state = AIPEState.REPORTING
        
        status = {
            "version": self.VERSION,
            "state": self._state.value,
            "enabled": self._enabled,
            "event_count": len(self._log),
            "context_keys": list(self._context.keys()),
            "last_event": self._log[-1].to_dict() if self._log else None
        }
        
        self._state = AIPEState.IDLE
        return status
    
    def get_recent_events(self, limit: int = 10, event_type: str = None) -> List[Dict]:
        """
        Get recent observed events. Read-only, no filtering logic beyond type.
        
        Args:
            limit: Max events to return (default: 10)
            event_type: Optional filter by event type
            
        Returns:
            List of event dicts (most recent first)
        """
        events = self._log[-limit*2:]  # Get more to allow filtering
        
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        return [e.to_dict() for e in events[-limit:]][::-1]  # Reverse for recent-first
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CORE: MIRROR CONTEXT (from PCE, no interpretation)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def update_context(self, ctx: Dict[str, Any]):
        """
        Mirror context from PCE. Store as-is, no interpretation.
        
        Args:
            ctx: Context dict from ProjectContextEngine
        """
        if not self._enabled:
            return
        
        self._context.update(ctx)
        self._log_event("context.update", "pce", {"keys": list(ctx.keys())})
    
    def get_context(self) -> Dict[str, Any]:
        """
        Get mirrored context. Returns copy, no reference.
        """
        return dict(self._context)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # UI INTERFACE (deterministic, no AI)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_presence_message(self) -> str:
        """
        Get presence message for UI. DETERMINISTIC — no AI generation.
        
        Returns fixed status string based on context, not generated text.
        """
        if not self._enabled:
            return "[AIPE DISABLED]"
        
        # Build deterministic status from context
        project = self._context.get("project", "unknown")
        event_count = len(self._log)
        
        # Fixed template — no AI, no LLM, no generation
        return f"[AIPE v{self.VERSION}] Observing: {project} | Events: {event_count}"
    
    def get_ui_payload(self) -> Dict[str, Any]:
        """
        Get UI-safe payload. Deterministic structure for dashboards.
        
        Returns:
            Dict with status, context, and recent events.
        """
        return {
            "aipe_version": self.VERSION,
            "state": self._state.value,
            "enabled": self._enabled,
            "presence": self.get_presence_message(),
            "context": {
                "project": self._context.get("project"),
                "dashboard": self._context.get("dashboard"),
                "dna_level": self._context.get("dna_level", 1)
            },
            "recent_events": self.get_recent_events(limit=5)
        }
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CONTROL (admin only)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def enable(self):
        """Enable AIPE observation."""
        self._enabled = True
        self._log_event("system", "admin", {"action": "enabled"})
        print("[AIPE] Enabled")
    
    def disable(self):
        """Disable AIPE observation."""
        self._log_event("system", "admin", {"action": "disabled"})
        self._enabled = False
        print("[AIPE] Disabled")
    
    def clear_log(self):
        """Clear observation log. Admin action, logged before clear."""
        self._log_event("system", "admin", {"action": "clear_log", "cleared_count": len(self._log)})
        self._log = self._log[-1:]  # Keep the clear event
        print("[AIPE] Log cleared")


# ═══════════════════════════════════════════════════════════════════════════════
# FACTORY FUNCTION (for PCE integration)
# ═══════════════════════════════════════════════════════════════════════════════

def create_read_only_aipe() -> AIPEngineV2:
    """
    Factory function to create AIPE instance.
    
    Use this instead of importing class directly to ensure
    proper initialization and governance compliance.
    """
    return AIPEngineV2()


# ═══════════════════════════════════════════════════════════════════════════════
# LEGACY COMPATIBILITY (redirects old calls)
# ═══════════════════════════════════════════════════════════════════════════════

class AIPEngine(AIPEngineV2):
    """
    Legacy alias for AIPEngineV2.
    
    WARNING: Old AIPE methods are REMOVED:
    - parse_intent() → Use intent_parser_v14.py
    - run_presence_loop() → REMOVED (violated Trinity)
    - handle_event() → Use observe()
    
    This alias exists only for import compatibility.
    """
    
    def __init__(self, pce=None):
        super().__init__()
        if pce:
            print("[AIPE] Note: PCE reference ignored (v2 is decoupled)")
    
    def parse_intent(self, text: str) -> dict:
        """REMOVED — Intent parsing must go through Trinity."""
        raise NotImplementedError(
            "AIPE.parse_intent() is REMOVED in v2. "
            "Use intent_parser_v14.py → Trinity chain instead. "
            "See: queen/policies/POL-017_no_shadow_cognition.md"
        )
    
    def run_presence_loop(self, prompt: str, context: dict):
        """REMOVED — LLM calls must go through Trinity."""
        raise NotImplementedError(
            "AIPE.run_presence_loop() is REMOVED in v2. "
            "Direct LLM calls violate Trinity governance. "
            "See: queen/policies/POL-017_no_shadow_cognition.md"
        )
    
    def handle_event(self, event: dict):
        """DEPRECATED — Use observe() instead."""
        self.observe(
            event_type=event.get("type", "unknown"),
            source=event.get("source", "legacy"),
            payload=event.get("payload", {})
        )


# ═══════════════════════════════════════════════════════════════════════════════
# TEST
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("AIPE — READ-ONLY OBSERVER TEST")
    print("=" * 60)
    
    aipe = AIPEngineV2()
    
    # Test observe
    aipe.observe("agent.output", "ui_agent", {"message": "Dashboard rendered"})
    aipe.observe("dna.alert", "dna_monitor", {"level": 2})
    aipe.observe("user.action", "terminal", {"command": "status"})
    
    # Test context mirror
    aipe.update_context({
        "project": "EVE-Trading",
        "dashboard": "ControlRoom",
        "dna_level": 1
    })
    
    # Test status
    print("\nStatus:")
    print(aipe.get_status())
    
    # Test UI payload
    print("\nUI Payload:")
    print(aipe.get_ui_payload())
    
    # Test presence message
    print("\nPresence Message:")
    print(aipe.get_presence_message())
    
    # Test recent events
    print("\nRecent Events:")
    for e in aipe.get_recent_events(limit=3):
        print(f"  {e['event_type']}: {e['payload']}")
    
    # Test legacy compatibility error
    print("\nLegacy method test:")
    legacy = AIPEngine()
    try:
        legacy.parse_intent("test")
    except NotImplementedError as e:
        print(f"  ✓ Correctly blocked: {str(e)[:50]}...")
    
    print("\n" + "=" * 60)
    print("AIPE TEST COMPLETE")
    print("=" * 60)

