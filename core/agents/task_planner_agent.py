# ========================================================================
# TaskPlannerAgent — Clean Build v2
# ========================================================================
# Breaks down a task into ordered steps before execution.
# Shows "agent thinking" — decomposition before action.
# No LLM required for known task types.
# ========================================================================

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TaskPlan:
    task:       str
    steps:      List[str]
    complexity: str      # simple | medium | complex
    task_type:  str = ""
    rationale:  str = ""

    def format(self) -> str:
        lines = [
            f"[TaskPlannerAgent] Task: {self.task}",
            f"Complexity: {self.complexity.upper()}",
            f"Type: {self.task_type or 'generic'}",
            "",
        ]
        for i, step in enumerate(self.steps, 1):
            lines.append(f"  {i}. {step}")
        if self.rationale:
            lines.append(f"")
            lines.append(f"Rationale: {self.rationale}")
        return "\n".join(lines)


class TaskPlannerAgent:
    """
    Decomposes tasks into ordered execution steps.

    Design:
    - Rule-based for known task types (deterministic, fast)
    - Generic decomposition for unknown tasks
    - Can optionally use EscalationEngine for complex tasks
    """

    NAME = "task_planner"

    TASK_TEMPLATES = {
        "api": [
            "Define data models and schemas",
            "Design endpoint structure (routes + methods)",
            "Implement request validation",
            "Implement business logic",
            "Add error handling and status codes",
            "Write tests",
            "Document endpoints (OpenAPI/Swagger)",
            "Deploy and monitor",
        ],
        "review": [
            "Parse and validate code syntax",
            "Check for common anti-patterns",
            "Analyze function complexity and length",
            "Check naming conventions",
            "Verify error handling",
            "Summarize findings with severity levels",
        ],
        "refactor": [
            "Identify code smells and violations",
            "Define target architecture",
            "Write tests before changing code",
            "Refactor in small, testable steps",
            "Verify tests pass after each step",
            "Update documentation",
        ],
        "test": [
            "Identify units to test",
            "Write unit tests for each function",
            "Write integration tests",
            "Add edge case coverage",
            "Measure coverage",
            "Add to CI pipeline",
        ],
        "deploy": [
            "Run test suite",
            "Build production artifact",
            "Configure environment variables",
            "Deploy to staging",
            "Smoke test staging",
            "Deploy to production",
            "Monitor logs and metrics",
        ],
        "debug": [
            "Reproduce the issue reliably",
            "Isolate the failing component",
            "Add logging/tracing around suspect code",
            "Form and test hypothesis",
            "Apply fix",
            "Verify fix and add regression test",
        ],
        "security_fix": [
            "Identify all instances of the security violation",
            "Assess risk level (RCE / injection / data leak)",
            "Remove or replace dangerous call with safe alternative",
            "Add input validation around the affected area",
            "Write a test that reproduces the vulnerability",
            "Verify the test passes after fix",
            "Document the change and reason in code comments",
        ],
        "quality_fix": [
            "Identify all flagged quality issues",
            "Add missing type annotations to functions",
            "Replace empty implementations (pass) with stubs or NotImplemented",
            "Replace print() calls with logging",
            "Remove or resolve TODO/FIXME markers",
            "Run linter and fix remaining warnings",
        ],
    }

    # Keywords → task type (ordered: more specific first)
    KEYWORD_MAP = [
        # Security (check before generic "fix")
        (["security error", "os.system", "arbitrary command",
          "injection", "rm -rf", "eval(", "exec(", "pickle"],   "security_fix"),

        # Quality (check before generic "fix")
        (["type annotation", "missing return", "code quality",
          "no implementation", "only pass"],                      "quality_fix"),

        # Standard types
        (["api", "endpoint", "rest", "fastapi", "flask", "server"], "api"),
        (["review", "granska", "inspect"],                          "review"),
        (["refactor", "clean", "rewrite", "restructure"],           "refactor"),
        (["test", "coverage", "unittest", "pytest"],                "test"),
        (["deploy", "release", "ship", "publish"],                  "deploy"),
        (["debug", "bug", "broken"],                                "debug"),
        (["fix"],                                                    "debug"),  # generic fix → debug
    ]

    def run(self, task: str, use_llm=None) -> TaskPlan:
        """
        Plan a task.

        Args:
            task:    Task description
            use_llm: Optional EscalationEngine for complex planning

        Returns:
            TaskPlan with ordered steps
        """
        task_type  = self._classify(task)
        complexity = self._complexity(task)

        if task_type and task_type in self.TASK_TEMPLATES:
            steps     = self.TASK_TEMPLATES[task_type]
            rationale = f"Matched task type '{task_type}' — using standard decomposition"
        elif use_llm and complexity == "complex":
            steps, rationale = self._llm_plan(task, use_llm)
            task_type = "llm_generated"
        else:
            steps, rationale = self._generic_plan(task)
            task_type = "generic"

        return TaskPlan(
            task=task,
            steps=steps,
            complexity=complexity,
            task_type=task_type,
            rationale=rationale,
        )

    def _classify(self, task: str) -> Optional[str]:
        t = task.lower()
        for keywords, task_type in self.KEYWORD_MAP:
            if any(kw in t for kw in keywords):
                return task_type
        return None

    def _complexity(self, task: str) -> str:
        word_count = len(task.split())
        if word_count > 20:
            return "complex"
        if word_count > 8:
            return "medium"
        return "simple"

    def _generic_plan(self, task: str):
        steps = [
            f"Analyze requirements: {task}",
            "Identify dependencies and constraints",
            "Break into subtasks",
            "Execute subtasks sequentially",
            "Validate output against requirements",
            "Document result",
        ]
        return steps, "No matching task template — using generic decomposition"

    def _llm_plan(self, task: str, llm):
        prompt = (
            f"Break down this task into 4-8 concrete, ordered steps. "
            f"Return only a numbered list, nothing else.\n\nTask: {task}"
        )
        try:
            result = llm.ask(prompt, complexity="simple")
            text = result.get("result", "") if isinstance(result, dict) else str(result)
            steps = [
                line.lstrip("0123456789.-) ").strip()
                for line in text.splitlines()
                if line.strip() and line.strip()[0].isdigit()
            ]
            if steps:
                return steps, "LLM-generated plan via EscalationEngine"
        except Exception:
            pass
        return self._generic_plan(task)
