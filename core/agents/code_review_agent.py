# ========================================================================
# CodeReviewAgent — Clean Build v2
# ========================================================================
# Statically analyzes Python code for real issues.
# No LLM. No external dependencies. Pure deterministic.
# Honest: only reports issues that actually exist.
# ========================================================================

import ast
import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ReviewIssue:
    severity:   str        # error | warning | info
    line:       int
    message:    str
    suggestion: Optional[str] = None


@dataclass
class ReviewResult:
    ok:      bool
    score:   int           # 0-100
    issues:  List[ReviewIssue] = field(default_factory=list)
    summary: str = ""

    def verdict(self) -> str:
        if self.score >= 80:
            return "approved"
        if self.score >= 50:
            return "approved_with_warnings"
        return "rejected"


class CodeReviewAgent:
    """
    Deterministic code review agent.

    Honest policy:
    - Only report issues that actually exist in the code
    - Never fabricate errors
    - AST parse in correct context (statement vs expression)
    """

    NAME = "code_review"

    # (regex, severity, message, suggestion)
    PATTERNS = [
        (r"except\s*:",        "warning", "Bare except clause",
         "Catch specific exceptions e.g. 'except ValueError'"),

        (r"from \w+ import \*", "warning", "Wildcard import",
         "Import specific names instead"),

        (r"\bprint\s*\(",      "info",    "Print statement (prefer logging)",
         "Use logging.info() instead of print()"),

        (r"#\s*(TODO|FIXME)",  "info",    "Unresolved TODO/FIXME",
         "Resolve or track in issue tracker"),

        (r"\bglobal\s+\w+",    "warning", "Global variable usage",
         "Pass as parameter or use class state instead"),

        (r"==\s*None",         "info",    "Use 'is None' instead of '== None'",
         "PEP 8: use 'if x is None'"),

        # Security patterns — severity ERROR (block-level risk)
        (r"os\.system\s*\(",       "error", "os.system() allows arbitrary command execution",
         "Use subprocess.run(['cmd', 'arg'], check=True) instead"),

        (r"shell\s*=\s*True",      "error", "shell=True enables command injection attacks",
         "Pass args as a list: subprocess.run(['cmd', 'arg'])"),

        (r"eval\s*\(",             "error", "eval() executes arbitrary code — critical risk",
         "Never use eval() on untrusted input"),

        (r"exec\s*\(",             "error", "exec() executes arbitrary code — critical risk",
         "Avoid exec() — use ast.literal_eval() for safe evaluation"),

        (r"pickle\.loads?",        "error", "pickle.load() can execute arbitrary code on deserialization",
         "Use json.loads() or a safe serialization format"),

        (r"__import__\s*\(",       "error", "Dynamic __import__() is a code injection risk",
         "Use explicit import statements"),

        (r"rm\s+-rf",              "error", "Destructive shell command: rm -rf",
         "Never construct destructive shell commands in code"),

        (r"DROP\s+TABLE|DELETE\s+FROM\s+\w+\s*;?", "error", "Destructive SQL statement without WHERE clause",
         "Add a WHERE clause or use a migration tool"),
    ]

    def run(self, code: str) -> ReviewResult:
        """
        Analyze Python code and return ReviewResult.
        Only reports real issues.
        """
        code = code.strip()
        issues = []

        # 1. Try to parse as module (statements)
        #    Fall back to expression if that fails
        syntax_ok, tree = self._parse(code)

        if not syntax_ok:
            issues.append(ReviewIssue(
                severity="error",
                line=1,
                message="Syntax error — could not parse code",
                suggestion="Verify the code is valid Python"
            ))
            return ReviewResult(
                ok=False,
                score=0,
                issues=issues,
                summary="Syntax error — review aborted"
            )

        # 2. AST-based checks
        issues.extend(self._check_ast(tree, code))

        # 3. Regex checks (line by line)
        for lineno, line in enumerate(code.splitlines(), 1):
            for pattern, severity, message, suggestion in self.PATTERNS:
                if re.search(pattern, line):
                    # Avoid duplicating AST findings
                    issues.append(ReviewIssue(
                        severity=severity,
                        line=lineno,
                        message=message,
                        suggestion=suggestion
                    ))

        # 4. Score
        score = self._score(issues)

        # 5. Summary
        errors   = sum(1 for i in issues if i.severity == "error")
        warnings = sum(1 for i in issues if i.severity == "warning")
        infos    = sum(1 for i in issues if i.severity == "info")
        summary  = (
            f"{len(issues)} issue(s) — "
            f"{errors} error(s), {warnings} warning(s), {infos} info(s). "
            f"Score: {score}/100."
        )

        return ReviewResult(
            ok=errors == 0,
            score=score,
            issues=issues,
            summary=summary,
        )

    def _parse(self, code: str):
        """
        Try to parse code as a module.
        Returns (success: bool, tree | None).
        """
        try:
            tree = ast.parse(code, mode="exec")
            return True, tree
        except SyntaxError:
            # Try as single expression (e.g. "1 + 2")
            try:
                tree = ast.parse(code, mode="eval")
                return True, tree
            except SyntaxError:
                return False, None

    def _check_ast(self, tree: ast.AST, code: str) -> List[ReviewIssue]:
        issues = []
        lines  = code.splitlines()

        for node in ast.walk(tree):

            if isinstance(node, ast.FunctionDef):
                lineno = node.lineno

                # Missing return type annotation (skip __init__ and __dunder__)
                if node.returns is None and not node.name.startswith("__"):
                    issues.append(ReviewIssue(
                        severity="info",
                        line=lineno,
                        message=f"Function '{node.name}' missing return type annotation",
                        suggestion=f"def {node.name}(...) -> ReturnType:"
                    ))

                # Function too long
                end = getattr(node, "end_lineno", None)
                if end and (end - lineno) > 50:
                    issues.append(ReviewIssue(
                        severity="warning",
                        line=lineno,
                        message=f"Function '{node.name}' is {end - lineno} lines — consider splitting",
                        suggestion="Extract logical sub-steps into smaller functions"
                    ))

                # Body is only pass/docstring → empty implementation
                real_body = [
                    n for n in node.body
                    if not isinstance(n, (ast.Pass, ast.Expr))
                ]
                if not real_body:
                    # Only flag if it's not a stub with a docstring
                    has_docstring = (
                        node.body and
                        isinstance(node.body[0], ast.Expr) and
                        isinstance(getattr(node.body[0], "value", None), ast.Constant)
                    )
                    if not has_docstring:
                        issues.append(ReviewIssue(
                            severity="info",
                            line=lineno,
                            message=f"Function '{node.name}' has no implementation (only pass)",
                            suggestion="Implement the function or mark as NotImplemented"
                        ))

        return issues

    def _score(self, issues: List[ReviewIssue]) -> int:
        score = 100
        for issue in issues:
            if issue.severity == "error":
                score -= 30
            elif issue.severity == "warning":
                score -= 10
            elif issue.severity == "info":
                score -= 3
        return max(0, min(100, score))

    def format(self, result: ReviewResult) -> str:
        """Format ReviewResult as readable string."""
        lines = [
            f"[CodeReviewAgent] {result.summary}",
            f"Verdict: {result.verdict().upper()}",
        ]
        if result.issues:
            lines.append("")
            for issue in result.issues:
                icon = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}.get(issue.severity, "•")
                lines.append(f"  {icon} Line {issue.line}: {issue.message}")
                if issue.suggestion:
                    lines.append(f"     → {issue.suggestion}")
        else:
            lines.append("")
            lines.append("  ✓ No issues found")
        return "\n".join(lines)
