# EVE — Evidence & Verification Engine

**Version:** 2.0.0  
**Architecture:** Multi-agent execution runtime with deterministic governance  
**Boot time:** < 1 second  

---

## What EVE is

EVE is an agent execution runtime where AI **proposes**, humans **decide**, and every action is **audited**.

The core principle: AI output is never trusted blindly. Every result passes through a validation layer before it reaches the user, and every action is cryptographically sealed in an append-only audit log.

---

## Architecture

```
Input
  │
  ▼
IntentAnalyzer          — deterministic intent classification (no LLM)
  │
  ▼
Orchestrator            — thin routing layer, delegates to registry
  │
  ├── PolicyEngine      — enforces constraints before any action runs
  │
  ├── AgentRegistry     — lazy-loads agents on first use
  │     ├── EscalationEngine   (LLM: Local 7B → Local 32B → Claude API)
  │     ├── CodeReviewAgent    (deterministic AST analysis)
  │     ├── TaskPlannerAgent   (task decomposition)
  │     └── ValidatorAgent     (output validation before delivery)
  │
  └── ExecutionLedger   — append-only, SHA-256 sealed audit log
```

---

## Key design decisions

**1. Separation of concerns**  
Each component has one responsibility. The Orchestrator does not know how agents are built. Agents do not know about the audit log. The PolicyEngine does not know what the task is.

**2. Lazy loading**  
No agent is imported or instantiated at boot. Agents are built on first use via the AgentRegistry. Boot time is under one second regardless of how many agents are registered.

**3. Deterministic where possible**  
`IntentAnalyzer`, `CodeReviewAgent`, `TaskPlannerAgent`, and `ValidatorAgent` contain no LLM calls. They produce the same output for the same input every time.

**4. LLM as escalation, not default**  
The `EscalationEngine` tries models in order: local 7B → local 32B → Claude API. LLM is used only when needed, and always governed by `PolicyEngine`.

**5. Every action is sealed**  
`ExecutionLedger` writes a SHA-256 sealed entry for every dispatch, escalation, and validation. Entries are cryptographically chained — tampering with any entry breaks all subsequent seals.

---

## Agents

### EscalationEngine
Multi-tier LLM routing. Tries local models first, escalates to Claude API on failure.  
Tiers: `tier1_7b` → `tier2_32b` → `tier3_claude`

### CodeReviewAgent
Deterministic Python code analysis using AST parsing and regex pattern matching.  
Detects: syntax errors, bare excepts, wildcard imports, security risks (`os.system`, `eval`, `exec`, `pickle`), missing type annotations, empty functions.  
No LLM. Same input always produces same output.

### TaskPlannerAgent
Decomposes a task description into ordered execution steps before any code runs.  
Uses a template library for known task types (api, review, refactor, test, deploy, debug).  
Falls back to generic decomposition or LLM planning for unknown tasks.

### ValidatorAgent
Validates agent output before it reaches the user.  
Checks: minimum length, no refusal phrases, no sensitive data, meaningful content, coherence with input.  
Hard rules: sensitive data or incoherent output always rejects regardless of score.

---

## Governance

**POL-017 — No action without audit trail**  
LLM calls require an active `ExecutionLedger`. Any attempt to call an LLM without an audit trail is blocked by `PolicyEngine`.

**POL-018 — No empty input**  
Empty input is rejected before routing.

---

## ExecutionLedger

Every entry contains:
- UTC timestamp
- Action type and actor
- Payload (what happened)
- SHA-256 seal of this entry
- Chain seal linking to previous entry

```json
{
  "timestamp": "2026-03-28T07:41:41.302962+00:00",
  "action": "escalation.tier1_7b",
  "actor": "escalation_engine",
  "status": "ok",
  "payload": {
    "intent": "explain",
    "model": "qwen2.5-coder-7b-instruct",
    "tier": "tier1_7b"
  },
  "seal": "07d52b27e5aa09a7ca65f133856927d0...",
  "chain_seal": "93dc50a389e07bd6b2095af9424d20..."
}
```

Ledger location: `D:\EVE\witness_store\audit_log\`

---

## Usage

```bash
cd D:\
python EVE/terminal.py
```

```
eve> what is EVE?                         → EscalationEngine (LLM)
eve> analyze def foo(): pass              → CodeReviewAgent + ValidatorAgent
eve> build an api                         → TaskPlannerAgent + ValidatorAgent
eve> status                               → system state + recent ledger entries
eve> help                                 → command reference
eve> exit                                 → quit
```

---

## Project structure

```
D:\EVE\
├── terminal.py                   ← entry point
├── core/
│   ├── routing/
│   │   ├── intent_analyzer.py    ← IntentAnalyzer
│   │   ├── orchestrator.py       ← Orchestrator
│   │   └── agent_registry.py     ← AgentRegistry
│   ├── escalation/
│   │   └── escalation_engine.py  ← EscalationEngine (Tier 1→2→3)
│   ├── agents/
│   │   ├── code_review_agent.py  ← CodeReviewAgent
│   │   ├── task_planner_agent.py ← TaskPlannerAgent
│   │   └── validator_agent.py    ← ValidatorAgent
│   ├── audit/
│   │   └── execution_ledger.py   ← ExecutionLedger
│   ├── policy/
│   │   └── policy_engine.py      ← PolicyEngine
│   └── cas/                      ← EventBus (Chain Awareness Signals)
└── witness_store/
    └── audit_log/                ← sealed entries on disk
```

---

## What this demonstrates

- **Agent orchestration** — routing, multi-agent pipelines, registry pattern
- **Controlled execution** — policy gates before LLM calls
- **Output validation** — every LLM result is validated before delivery  
- **Deterministic reasoning** — code review and planning without LLM
- **Audit trail** — cryptographically sealed, append-only log
- **Lazy loading** — no blocking I/O at boot, agents load on demand

---

*Built as a demonstration of production-grade agent system design.*  
*Core concept: AI as a reasoning layer inside a governed execution pipeline.*
