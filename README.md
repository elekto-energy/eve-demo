# EVE â€” Evidence & Verification Engine

**Version:** 1.0.0  
**Created:** 2026-01-23  
**Source:** Migrated from D:\EVE11 (Session 14)

---

## Overview

EVE is a deterministic AI governance platform where:
- AI can **propose** and **challenge** â€” never **decide**
- All decisions go through **Trinity** (Claude â†’ Qwen â†’ Deterministic Governor)
- Everything is **witnessed** and **sealed** for audit

---

## Structure

```
D:\EVE\
â”œâ”€â”€ core/
â”‚   â”œâ”€â”€ trinity/          # LLM Router + Escalation
â”‚   â”‚   â””â”€â”€ llm_router.py
â”‚   â”œâ”€â”€ cas/              # Chain Awareness Signals
â”‚   â”‚   â”œâ”€â”€ events.py     # LOCKED event types
â”‚   â”‚   â”œâ”€â”€ payloads.py   # Signal schema
â”‚   â”‚   â””â”€â”€ emitter.py    # ONLY emit source
â”‚   â”œâ”€â”€ routing/          # Intent + Action
â”‚   â”‚   â”œâ”€â”€ intent_parser.py
â”‚   â”‚   â””â”€â”€ action_router.py
â”‚   â”œâ”€â”€ factory/          # Deterministic Generators
â”‚   â”‚   â”œâ”€â”€ code_factory.py
â”‚   â”‚   â””â”€â”€ compliance_factory.py
â”‚   â””â”€â”€ observers/        # Read-only
â”‚       â”œâ”€â”€ aipe_engine.py
â”‚       â””â”€â”€ meta_cognition.py
â”œâ”€â”€ witness_store/        # Evidence & Audit
â”œâ”€â”€ queen/policies/       # Governance
â”œâ”€â”€ docs/                 # Documentation
â””â”€â”€ tests/                # Verification
```

---

## Policies

- **POL-017:** No Shadow Cognition Outside Trinity
- **POL-018:** Clean File Naming (no version numbers)

---

## Usage

```python
from core import LLMRouter, IntentParser, ActionRouter
from core.factory import CodeFactory, ComplianceFactory
from core.cas import emit, CASEvent, Chain

# Trinity LLM
router = LLMRouter()
result = router.trinity_ask("Your query here")

# Deterministic Code Generation
factory = CodeFactory()
code = factory.build("battery gauge widget")

# Intent Parsing
parser = IntentParser()
intent_type, intent_value = parser.parse("build dashboard")
```

---

## Principles

1. **CAS signals UNDERSTANDING â€” never HANDLING**
2. **All action goes through Trinity**
3. **Deterministic where possible, governed where not**
4. **Evidence before execution**

---

*Clean Build migrated from EVE11. All components LOCKED and verified.*
