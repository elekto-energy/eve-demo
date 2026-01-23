# ========================================================================
# POL-017: NO SHADOW COGNITION OUTSIDE TRINITY
# ========================================================================
# Status: LOCKED
# Created: 2026-01-22 (Session 10)
# Author: Joakim Norberg (Architect)
# ========================================================================

## PRINCIP (LÅST)

> All AI cognition must pass through Trinity.
> No component may operate as a "shadow brain" outside the governed LLM layer.

---

## DEFINITION

**Shadow Cognition:** Any AI reasoning, text generation, or decision-making that occurs outside the Trinity governance layer (LLMRouter).

---

## FORBIDDEN ACTIONS

No component may:
- ❌ Parse intents outside `intent_parser.py`
- ❌ Call LLMs outside `llm_router.py` (Trinity)
- ❌ Generate text in witness-mode contexts
- ❌ Make autonomous decisions without Trinity approval
- ❌ Bypass escalation hierarchy (7B → 32B → Claude)

---

## COMPONENT CLASSIFICATIONS

### OBSERVER Class
```
Allowed:    observe, log, read, report, mirror
Forbidden:  parse, generate, decide, route, call_llm
Examples:   aipe_engine.py, meta_cognition.py, reflexion_engine.py
```

### TRINITY Class (governed LLM layer)
```
Requirements: 
  - Must log all decisions
  - witness_store integration
  - CAS signal emission
Examples:   llm_router.py
```

### DETERMINISTIC Class
```
Requirements:
  - No LLM calls
  - Reproducible output
  - Same input → same output
Examples:   code_factory.py, compliance_factory.py, intent_parser.py
```

### RESTRICTED Class (zone-bound)
```
Requirements:
  - Explicit zone policy
  - No production access without fix
Examples:   ai_agent.py (R&D only)
```

---

## COMPLIANCE VERIFICATION

Each component must declare its class in header:

```python
# ========================================================================
# COMPONENT: example_engine.py
# CLASS: OBSERVER
# POL-017: COMPLIANT
# ========================================================================
```

---

## ENFORCEMENT

1. **Code Review:** All new components must declare class
2. **AIPE Audit:** Periodic compliance checks
3. **CAS Monitoring:** Detect unauthorized LLM calls
4. **Gate Blocking:** Non-compliant components blocked from production

---

## EXCEPTIONS

None. All AI cognition must pass through Trinity.

---

## RATIONALE

1. **Auditability:** All AI decisions must be traceable
2. **Governance:** Human oversight at every cognitive step
3. **Security:** Prevent unauthorized AI actions
4. **Compliance:** Meet regulatory requirements for AI systems

---

## RELATED POLICIES

- **POL-018:** Clean File Naming Convention

---

## VIOLATION CONSEQUENCES

| Severity | Action |
|----------|--------|
| Minor | Warning, fix required |
| Major | Component disabled |
| Critical | Immediate rollback |

---

*This policy is LOCKED and can only be changed via formal governance decision.*
