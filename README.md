# EVE — Evidence & Verification Engine

> AI proposes. Humans decide. Everything is audited.

EVE is an agent execution runtime built around one principle: **AI output should never be trusted blindly**. Every result is routed through a deterministic pipeline, validated before delivery, and cryptographically sealed in an append-only audit log.

Boot time: **< 1 second**. No GPU required. No heavy dependencies at startup.

---

## Why EVE exists

Most agent systems route input to an LLM and return whatever comes back. EVE does something different:

1. **Classify** the intent deterministically — no LLM involved
2. **Gate** the action through a policy engine before anything runs
3. **Execute** via the appropriate agent (deterministic or LLM-backed)
4. **Validate** the output before it reaches the user
5. **Seal** every action in a cryptographic audit trail

The result is a system where AI is a reasoning layer inside a governed pipeline — not a free-form text generator.

---

## Architecture

```
Input
  │
  ▼
IntentAnalyzer          deterministic classification (no LLM)
  │
  ▼
Orchestrator            thin routing layer
  │
  ├── PolicyEngine      enforces constraints before execution
  │     POL-017: no LLM call without active audit trail
  │     POL-018: no empty input
  │
  ├── AgentRegistry     lazy-loads agents on first use
  │     ├── EscalationEngine    Local 7B → Local 32B → Claude API
  │     ├── CodeReviewAgent     deterministic AST analysis
  │     ├── TaskPlannerAgent    task decomposition
  │     └── ValidatorAgent      output validation before delivery
  │
  └── ExecutionLedger   append-only, SHA-256 sealed audit log
```

---

## Agents

### EscalationEngine
Multi-tier LLM routing. Tries the cheapest model first, escalates on failure.

```
Tier 1 → Local 7B   (~3s,  fast)
Tier 2 → Local 32B  (~30s, capable)
Tier 3 → Claude API (~5s,  authoritative fallback)
```

Each response includes `tier`, `model`, and `escalation_path` — you always know how the answer was generated.

### CodeReviewAgent
Deterministic Python analysis using AST parsing. No LLM.

Detects: syntax errors, bare excepts, wildcard imports, missing type annotations, empty functions, and security risks (`os.system`, `eval`, `exec`, `pickle`, `shell=True`).

Security issues are `error` severity — not warnings.

### TaskPlannerAgent
Decomposes a task into ordered steps **before** execution. Shows agent reasoning, not just output.

Knows task templates for: `api`, `review`, `refactor`, `test`, `deploy`, `debug`, `security_fix`, `quality_fix`.

### ValidatorAgent
Validates every agent output before it reaches the user. Hard rules: sensitive data or incoherent output always rejects regardless of score.

---

## ExecutionLedger

Every action is sealed with SHA-256 and cryptographically chained:

```json
{
  "timestamp": "2026-03-28T07:41:41+00:00",
  "action": "escalation.tier1_7b",
  "actor": "escalation_engine",
  "status": "ok",
  "payload": {
    "intent": "explain",
    "model": "qwen2.5-coder-7b-instruct",
    "tier": "tier1_7b"
  },
  "seal": "07d52b27e5aa09a7ca65f1...",
  "chain_seal": "93dc50a389e07bd6b209..."
}
```

Tampering with any entry breaks all subsequent seals.

---

## Demo

```bash
cd D:\  # or wherever EVE lives
python EVE/terminal.py
```

```
eve> analyze import os; os.system("rm -rf /")
```
```
[CodeReviewAgent] 2 issue(s) — 2 error(s). Score: 40/100. Verdict: REJECTED
  ❌ os.system() allows arbitrary command execution
  ❌ Destructive shell command: rm -rf
[TaskPlannerAgent] security_fix plan → 7 steps
[ValidatorAgent] APPROVED
```

```
eve> build a rest api
```
```
[TaskPlannerAgent] api plan → 8 steps
[ValidatorAgent] APPROVED 100/100
```

```
eve> what is EVE?
```
```
EscalationEngine: tier1_7b → response in 3s
```

```
eve> status
```
```json
{
  "agents_loaded": ["code_review", "task_planner", "validator", "escalation"],
  "policy_actions": ["llm_call", "build", "patch", "*"],
  "recent_entries": [...]
}
```

---

## Key design decisions

**Lazy loading** — no agent is imported at boot. Agents load on first use. Boot time stays under one second regardless of how many agents are registered.

**Deterministic first** — `IntentAnalyzer`, `CodeReviewAgent`, `TaskPlannerAgent`, and `ValidatorAgent` contain no LLM calls. Same input, same output, every time.

**LLM as escalation** — the `EscalationEngine` uses LLM only when needed, always after a policy gate, always with output validation.

**Every action is sealed** — `ExecutionLedger` writes a SHA-256 entry for every dispatch, escalation, and validation. The chain_seal links entries — tampering is detectable.

---

## Project structure

```
EVE/
├── terminal.py                     entry point
├── core/
│   ├── routing/
│   │   ├── intent_analyzer.py      IntentAnalyzer
│   │   ├── orchestrator.py         Orchestrator
│   │   └── agent_registry.py       AgentRegistry
│   ├── escalation/
│   │   └── escalation_engine.py    EscalationEngine (Tier 1→2→3)
│   ├── agents/
│   │   ├── code_review_agent.py    CodeReviewAgent
│   │   ├── task_planner_agent.py   TaskPlannerAgent
│   │   └── validator_agent.py      ValidatorAgent
│   ├── audit/
│   │   └── execution_ledger.py     ExecutionLedger
│   ├── policy/
│   │   └── policy_engine.py        PolicyEngine
│   └── cas/                        EventBus (Chain Awareness Signals)
└── witness_store/
    └── audit_log/                  sealed entries on disk
```

---

## Requirements

```
Python 3.11+
requests
```

No GPU. No embeddings. No vector database. The core system has no heavy dependencies.

---

## Background

EVE started as an internal AI governance runtime for regulated industries — where AI hallucination is not just inconvenient, it's a liability. The architecture is built around the idea that AI should operate as a **reasoning layer inside a controlled execution pipeline**, not as a source of truth.

The deterministic approach to routing, validation, and audit pre-dates most agent frameworks. This is a production-oriented implementation of those principles.

---

*Built by [Joakim Eklund](https://github.com/elekto-energy) / Organiq Sweden AB*
