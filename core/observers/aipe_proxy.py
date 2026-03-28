"""
AIPE Proxy
-----------
Read-only bridge between:
- AI Presence Engine (AIPEngine)
- Project Context Engine (PCE)
- UI (PresencePanel / dashboards)

Design goal (per EVE System Bible):
AIPE is an advisory presence layer and must NOT block, reroute or mutate agent selection.
It is allowed to *reflect* and *explain* what the system is doing.

CLASSIFICATION: OBSERVER
  - Read-only bridge
  - Does NOT decide routing
  - Does NOT execute actions
  - Only mirrors state for UI / logs
  - POL-017 COMPLIANT
  - CAS Integration (2026-01-25)
"""
from __future__ import annotations

import time
import sys
from pathlib import Path
from typing import Any, Dict, Optional

# CAS Integration
try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from cas import emit, CASEvent, Chain, Severity
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False


class AIPEProxy:
    """
    UI-safe, read-only facade around AIPEngine + PCE context.

    - Does NOT decide routing
    - Does NOT execute actions
    - Only mirrors state for UI / logs
    """

    def __init__(self, pce: Any = None, aipe_engine: Any = None, seal: Any = None):
        self.pce = pce
        self.aipe = aipe_engine or getattr(pce, "aipe", None)
        self.seal = seal

        self.state: str = "idle"
        self.message_override: Optional[str] = None

        self.last_intent: Optional[str] = None
        self.last_raw: Optional[str] = None
        self.last_meta: Dict[str, Any] = {}
        self.last_event: Optional[Dict[str, Any]] = None

        self._state_override: Optional[str] = None
        self._last_update_ts: float = time.time()
        
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.COMPONENT_READY,
                chain=Chain.SYSTEM,
                emitter="aipe_proxy",
                severity=Severity.INFO,
                details={"component": "AIPEProxy", "mode": "observer"}
            )

    # -------------------------
    # Public UI-facing methods
    # -------------------------

    def get_presence_message(self) -> str:
        """Preferred Python method name."""
        if self.message_override:
            return self.message_override

        if self.aipe and hasattr(self.aipe, "get_presence_message"):
            try:
                return str(self.aipe.get_presence_message())
            except Exception:
                return ""

        # fallback: simple context summary
        ctx = self._ctx()
        proj = ctx.get("project") or "Okänt projekt"
        dash = ctx.get("dashboard") or "Ingen dashboard"
        return f"AIPE: {proj} / {dash}"

    # JS-friendly aliases used in some UI codebases
    def getPresenceMessage(self) -> str:  # noqa: N802
        return self.get_presence_message()

    def getState(self) -> str:  # noqa: N802
        return self.state

    def to_payload(self) -> Dict[str, Any]:
        """
        Payload aligned to PresencePanel example:
        {
          state, message, project, dashboard, activeAgents, dnaLevel, systemStatus, sealSummary
        }
        """
        ctx = self._ctx()
        return {
            "state": self.state,
            "message": self.get_presence_message(),
            "project": ctx.get("project"),
            "dashboard": ctx.get("dashboard"),
            "activeAgents": ctx.get("active_agents", []),
            "dnaLevel": ctx.get("dna_level"),
            "systemStatus": ctx.get("system_status", {}),
            "sealSummary": self._seal_summary(),
            "meta": {
                "lastIntent": self.last_intent,
                "lastRaw": self.last_raw,
                "lastEvent": self.last_event,
                **(self.last_meta or {}),
            },
        }

    def to_json(self) -> Dict[str, Any]:
        return self.to_payload()

    # -------------------------
    # Router-facing reflection
    # -------------------------

    def reflect_intent(self, aipe_intent: Optional[str], raw: Optional[str] = None, meta: Optional[Dict[str, Any]] = None) -> None:
        """
        Called by router BEFORE executing.
        """
        self.last_intent = aipe_intent
        if raw is not None:
            self.last_raw = str(raw)

        if meta:
            self.last_meta = dict(meta)

        # Mirror into underlying engine without letting it route anything.
        if self.aipe is not None:
            try:
                setattr(self.aipe, "last_intent", aipe_intent)
            except Exception:
                pass

        self._update_state()
        self._last_update_ts = time.time()
        
        # CAS: Signal intent reflection
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.CHAIN_OK,
                chain=Chain.SYSTEM,
                emitter="aipe_proxy",
                severity=Severity.INFO,
                details={
                    "operation": "reflect_intent",
                    "intent": aipe_intent,
                    "state": self.state
                }
            )

    def reflect_result(self, result: Any, meta: Optional[Dict[str, Any]] = None) -> None:
        """
        Called by router AFTER executing.
        We never mutate the result — only mirror.
        """
        if meta:
            self.last_meta = {**(self.last_meta or {}), **dict(meta)}

        # optional: store a short preview
        try:
            preview = str(result)
            if len(preview) > 600:
                preview = preview[:600] + "…"
            self.last_meta["lastResultPreview"] = preview
        except Exception:
            pass

        self._update_state(done=True)
        self._last_update_ts = time.time()
        
        # CAS: Signal result reflection
        if CAS_AVAILABLE:
            emit(
                event=CASEvent.CHAIN_OK,
                chain=Chain.SYSTEM,
                emitter="aipe_proxy",
                severity=Severity.INFO,
                details={
                    "operation": "reflect_result",
                    "intent": self.last_intent,
                    "state": self.state
                }
            )

    def set_state_override(self, state: Optional[str]) -> None:
        """Force state for UI (rare)."""
        self._state_override = state
        self._update_state()

    # -------------------------
    # EventBus hook
    # -------------------------

    def handle_event(self, event: Dict[str, Any]) -> None:
        """
        Safe event handler. May be subscribed to EventBus.
        """
        self.last_event = event
        # Pass-through to underlying engine if it supports it.
        if self.aipe and hasattr(self.aipe, "handle_event"):
            try:
                self.aipe.handle_event(event)
            except Exception:
                pass

        # If DNA changes, update UI severity.
        self._update_state()
        self._last_update_ts = time.time()

    # -------------------------
    # Internals
    # -------------------------

    def _ctx(self) -> Dict[str, Any]:
        try:
            if self.pce is not None and hasattr(self.pce, "context"):
                ctx = getattr(self.pce, "context")
                if isinstance(ctx, dict):
                    return ctx
        except Exception:
            pass
        return {}

    def _seal_summary(self) -> Any:
        if self.seal is None:
            return None
        for attr in ("get_summary", "summary", "to_summary", "to_dict"):
            if hasattr(self.seal, attr):
                try:
                    v = getattr(self.seal, attr)
                    return v() if callable(v) else v
                except Exception:
                    continue
        return str(self.seal)

    def _dna_level(self) -> Optional[str]:
        ctx = self._ctx()
        v = ctx.get("dna_level")
        if v is None and self.aipe is not None:
            v = getattr(self.aipe, "dna_level", None)
        return str(v) if v is not None else None

    def _update_state(self, done: bool = False) -> None:
        if self._state_override:
            self.state = self._state_override
            return

        dna = (self._dna_level() or "").upper()
        # Severity first (chapter43)
        if "L3" in dna:
            self.state = "critical"
            return
        if "L2" in dna:
            self.state = "warning"
            return

        intent = (self.last_intent or "").lower()

        if done:
            # After action completes: go idle unless we are in advisory mode.
            if intent.startswith("ask."):
                self.state = "advising"
            else:
                self.state = "idle"
            return

        # During processing: map intents to states (chapter43)
        if intent in ("ask.status", "ask.explain"):
            self.state = "advising"
        elif intent in ("ui.navigate", "request.optimize", "request.analysis", "chat.interact"):
            self.state = "thinking"
        elif intent:
            # default: if we have an intent, we are "thinking"
            self.state = "thinking"
        else:
            self.state = "idle"
