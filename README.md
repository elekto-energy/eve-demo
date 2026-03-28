# EVE — Evidence & Verification Engine

> AI proposes. Humans decide. Everything is audited.

EVE is an agent execution runtime designed to make AI systems predictable, auditable, and safe in real-world environments.

Instead of routing input directly to an LLM and returning whatever comes back, EVE runs every task through a structured pipeline: classify → gate → execute → validate → seal.

---

## The problem EVE solves

Modern AI systems suffer from:

- Non-deterministic outputs — same input, different result
- No execution control — LLM runs on everything, even simple tasks
- No output validation — bad output reaches the user
- No audit trail — nothing to inspect when something goes wrong

EVE addresses all four.

---

## Architecture

```
Input
  │
  ▼
IntentAnalyzer       — deterministic classification, no LLM
  │
  ▼
Orchestrator         — routes to the correct agent
  │
  ├── PolicyEngine   — enforces constraints before execution
  │
  ├── AgentRegistry  — lazy-loads agents on first use
  │     ├── EscalationEngine   Local 7B → Local 32B → Claude API
  │     ├── CodeReviewAgent    deterministic AST analysis
  │     ├── TaskPlannerAgent   task decomposition before execution
  │     └── ValidatorAgent     output validation before delivery
  │
  └── ExecutionLedger — append-only, SHA-256 sealed audit log
```

---

## Execution flow

```
input → Orchestrator → PolicyEngine → Agent → ValidatorAgent → ExecutionLedger → output
```

Every step is logged. Every LLM call is gated by policy. Every output is validated before the user sees it.

---

## Agents

**EscalationEngine** — multi-tier LLM routing
- Tier 1: Local 7B model (~3s)
- Tier 2: Local 32B model (~30s)
- Tier 3: External Claude API (~5s)

Escalates only when needed. Every response includes which tier answered.

**CodeReviewAgent** — deterministic Python analysis via AST
- Detects: syntax errors, security risks (`os.system`, `eval`, `exec`, `shell=True`), missing type hints, bare excepts
- Security issues are `error` severity — not warnings
- No LLM involved

**TaskPlannerAgent** — decomposes tasks before execution
- Breaks down: `api`, `refactor`, `test`, `deploy`, `debug`, `security_fix`, `quality_fix`
- Shows agent reasoning, not just output

**ValidatorAgent** — validates output before delivery
- Checks: length, coherence, sensitive data, rejection phrases
- Hard rules: sensitive data or incoherence always rejects

---

## Demo

```bash
python EVE/terminal.py
```

```
eve> analyze import os; os.system("rm -rf /")
```
```
[CodeReviewAgent] 2 errors. Score: 40/100. Verdict: REJECTED
  ❌ os.system() allows arbitrary command execution
  ❌ Destructive shell command: rm -rf
[TaskPlannerAgent] security_fix → 7 steps
[ValidatorAgent] APPROVED
```

```
eve> build a rest api
```
```
[TaskPlannerAgent] api → 8 steps
[ValidatorAgent] APPROVED 100/100
```

```
eve> status
```
```json
{
  "agents_loaded": ["code_review", "task_planner", "validator", "escalation"],
  "recent_entries": [...]
}
```

---

## Key design decisions

**Lazy loading** — no agent loads at boot. Boot time is under one second.

**Deterministic first** — classification, code review, and planning use no LLM.

**LLM as escalation** — EscalationEngine runs only after policy approval and only when no deterministic path exists.

**Cryptographic audit trail** — every action is SHA-256 sealed and chain-linked. Tampering breaks the chain.

---

## Vision

EVE is not a chatbot.

It is an execution system for AI — where models propose, but the system decides.

The goal: make AI safe to operate in environments where hallucination, non-determinism, and lack of traceability are not acceptable.

---

## Requirements

```
Python 3.11+
requests
```

No GPU required. No embeddings. No vector database at startup.

---

*Built by [Joakim Eklund](https://github.com/elekto-energy) / Organiq Sweden AB*
