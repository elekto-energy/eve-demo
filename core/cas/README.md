# CAS — Chain Awareness Signals

**Location:** `core/V14/cas/`  
**Purpose:** EVE's nervous system — signals health and understanding  
**Status:** CANONICAL IMPLEMENTATION

---

## 🎯 Core Principle

```
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   CAS signalerar FÖRSTÅELSE — aldrig HANDLING.                    ║
║   All handling går via Trinity.                                   ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
```

---

## 📦 Module Structure

```
cas/
├── __init__.py       ← Public API exports
├── events.py         ← Canonical event types (LOCKED)
├── payloads.py       ← Signal schema/contracts
├── emitter.py        ← ONLY allowed way to emit
└── README.md         ← This file
```

---

## 🔐 Usage Contract

### The ONLY Way to Emit

```python
from cas import emit

# Emit a signal
emit(
    event=CASEvent.CHAIN_BREAK,
    chain=Chain.TRINITY,
    emitter="llm_router_v14",
    reason="MODEL_UNAVAILABLE",
    severity=Severity.WARNING,
    details={"model": "qwen-32b", "error": "timeout"}
)
```

### What Signals Do

- ✅ Record that something happened
- ✅ Show health status in Control Room
- ✅ Enable replay and audit
- ✅ Help humans understand system state

### What Signals Do NOT Do

- ❌ Stop the system
- ❌ Trigger automatic recovery
- ❌ Make decisions
- ❌ Modify behavior
- ❌ Control flow

---

## 📊 Event Types (LOCKED)

| Event | Meaning | Severity |
|-------|---------|----------|
| `CHAIN_OK` | All invariants satisfied | INFO |
| `CHAIN_BREAK` | Required input missing | WARNING |
| `INVARIANT_VIOLATION` | Logic constraint broken | CRITICAL |
| `MEMORY_GAP` | Expected storage missing | WARNING |
| `UNSYNCED_COMPONENT` | Component out of sync | INFO |
| `TRINITY_ESCALATION` | LLM escalated to higher tier | INFO |
| `WITNESS_STORED` | Evidence recorded | INFO |
| `POLICY_CHECK` | Policy evaluated | INFO |

---

## 📋 Signal Storage

Signals are stored in:
```
witness_store/system_signals/
├── 2026-01/
│   ├── SIGNAL-20260123-000001.json
│   └── ...
└── .signal_sequence.json
```

**Policy:** APPEND-ONLY (signals are never modified or deleted)

---

## 🔗 Integration Points

| Component | Emits | Events |
|-----------|-------|--------|
| `llm_router_v14.py` | Yes | TRINITY_ESCALATION, CHAIN_BREAK |
| `witness_store` | Yes | WITNESS_STORED |
| `compliance_factory` | Yes | CHAIN_OK, POLICY_CHECK |
| `code_factory` | Yes | CHAIN_OK |
| Observers | No | (read-only) |

---

## ⚠️ Rules

1. **Single Source:** All emit calls MUST go through `cas.emit()`
2. **No Direct Writes:** Never write to witness_store/system_signals directly
3. **Immutable Events:** Event types in `events.py` are LOCKED
4. **Schema Required:** All signals must match `payloads.py` schema

---

*This module is the canonical CAS implementation. No other emit mechanism is allowed.*
