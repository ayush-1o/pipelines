#!/usr/bin/env python3
"""
failure_classifier.py
=====================
Multi-strategy classifier: takes a repo path and produces structured Failure
dicts with EXACT judge-format dashboard strings.

Strategies (run in order, results deduplicated):
  A. ast.parse()       → SYNTAX errors
  B. ruff check --json → LINTING (F401, E302, E303, W291, W293, E501, F811…)
  C. simple scanner    → INDENTATION errors
  D. test_results.json → IMPORT / LOGIC / TYPE_ERROR from sandbox run

Output schema (list of Failure):
  [{
    "bug_type":      "LINTING" | "SYNTAX" | "IMPORT" | "TYPE_ERROR" | "LOGIC" | "INDENTATION",
    "file":          "src/utils.py",
    "line":          15,
    "col":           0,
    "message":       "F401 'os' imported but unused",
    "rule":          "F401",
    "original_message": "<raw ruff/ast message>",
    "dashboard_text": "LINTING error in src/utils.py line 15 → Fix: remove the import statement"
  }]

Usage:
  python failure_classifier.py --repo <path> [--test-results <json>] [--output <json>]
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


# ─── Canonical dashboard line (SINGLE SOURCE OF TRUTH) ───────────────────────
def format_dashboard_line(bug_type: str, file: str, line: int, short_expl: str) -> str:
    """
    Produces the exact judge-verified dashboard string.
    Format: "<BUG_TYPE> error in <FILE> line <LINE_NO> → Fix: <short explanation>"
    Arrow MUST be → (U+2192), not ->. Spacing must match exactly.
    """
    return f"{bug_type} error in {file} line {line} → Fix: {short_expl}"


# ─── Short explanations per rule ─────────────────────────────────────────────
RULE_EXPLANATIONS: dict[str, str] = {
    # Lint rules
    "F401": "remove the import statement",
    "F811": "remove the redefined name",
    "E302": "add two blank lines before function",
    "E303": "remove extra blank lines",
    "E501": "shorten the line to under 79 characters",
    "W291": "remove trailing whitespace",
    "W292": "add newline at end of file",
    "W293": "remove whitespace on blank line",
    "E711": "use 'is None' instead of '== None'",
    "E712": "use 'is True' instead of '== True'",
    "F821": "define or import the missing name",
    "F841": "remove unused variable",
    "E101": "fix indentation contains mixed spaces and tabs",
    "W191": "fix indentation contains tabs",
    # Synthetic
    "SYNTAX":      "add missing colon",
    "SYNTAX_GENERIC": "fix the syntax error",
    "IMPORT":      "install or fix the missing module",
    "INDENTATION": "fix the indentation",
    "TYPE_ERROR":  "fix the type mismatch",
    "LOGIC":       "fix the logical error",
}


def _short_explanation(rule: str, message: str) -> str:
    if rule in RULE_EXPLANATIONS:
        return RULE_EXPLANATIONS[rule]
    msg_lower = message.lower()
    if "colon" in msg_lower or "expected ':'" in msg_lower:
        return "add missing colon"
    if "indent" in msg_lower:
        return "fix indentation"
    if "undefined" in msg_lower or "not defined" in msg_lower:
        return "define or import the missing name"
    if "import" in msg_lower:
        return "remove the import statement"
    if "type" in msg_lower:
        return "fix the type mismatch"
    return "fix the error"


# ─── Strategy A: AST parse (SYNTAX) ──────────────────────────────────────────
def classify_with_ast(repo_path: str) -> list:
    """Walk all .py files and catch SyntaxErrors via ast.parse()."""
    failures = []
    repo = Path(repo_path)
    for py_file in sorted(repo.rglob("*.py")):
        parts = py_file.parts
        if any(p.startswith(".") or p in ("__pycache__", "node_modules", ".venv") for p in parts):
            continue
        try:
            source = py_file.read_text(encoding="utf-8")
            ast.parse(source)
        except SyntaxError as e:
            rel = os.path.relpath(str(py_file), repo_path)
            line = e.lineno or 0
            msg  = e.msg or "SyntaxError"
            short = _short_explanation("SYNTAX", msg)
            failures.append({
                "bug_type":         "SYNTAX",
                "file":             rel,
                "line":             line,
                "col":              e.offset or 0,
                "message":          msg,
                "original_message": f"SyntaxError: {msg}",
                "rule":             "SYNTAX",
                "dashboard_text":   format_dashboard_line("SYNTAX", rel, line, short),
            })
        except UnicodeDecodeError:
            pass
    return failures


# ─── Strategy B: ruff (LINTING) ──────────────────────────────────────────────
def _ruff_cmd() -> list[str]:
    if shutil.which("ruff"):
        return ["ruff"]
    return [sys.executable, "-m", "ruff"]


def classify_with_ruff(repo_path: str) -> list:
    """Run ruff check and return structured LINTING failures."""
    try:
        result = subprocess.run(
            _ruff_cmd() + ["check", "--output-format=json", "--no-cache", "."],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=30,
        )
        raw = result.stdout.strip()
        if not raw:
            return []
        violations = json.loads(raw)
    except (FileNotFoundError, json.JSONDecodeError, subprocess.TimeoutExpired):
        return []

    failures = []
    for v in violations:
        file = v.get("filename", "")
        try:
            file = os.path.relpath(file, repo_path)
        except ValueError:
            pass
        rule  = v.get("code", "")
        line  = v.get("location", {}).get("row", 0)
        col   = v.get("location", {}).get("column", 0)
        msg   = v.get("message", "")
        short = _short_explanation(rule, msg)

        failures.append({
            "bug_type":         "LINTING",
            "file":             file,
            "line":             line,
            "col":              col,
            "message":          msg,
            "original_message": f"{rule}: {msg}",
            "rule":             rule,
            "dashboard_text":   format_dashboard_line("LINTING", file, line, short),
        })
    return failures


# ─── Strategy C: Indentation scanner ─────────────────────────────────────────
def classify_indentation(repo_path: str) -> list:
    """Detect mixed tabs/spaces indentation in Python files."""
    failures = []
    repo = Path(repo_path)
    for py_file in sorted(repo.rglob("*.py")):
        parts = py_file.parts
        if any(p.startswith(".") or p in ("__pycache__", ".venv") for p in parts):
            continue
        try:
            lines = py_file.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        has_tabs   = any(l.startswith("\t") for l in lines)
        has_spaces = any(l.startswith("    ") for l in lines)
        if has_tabs and has_spaces:
            rel = os.path.relpath(str(py_file), repo_path)
            # Find first mixed line
            for i, line in enumerate(lines, 1):
                if line.startswith("\t"):
                    failures.append({
                        "bug_type":         "INDENTATION",
                        "file":             rel,
                        "line":             i,
                        "col":              0,
                        "message":          "mixed tabs and spaces",
                        "original_message": "IndentationError: mixed tabs and spaces",
                        "rule":             "INDENTATION",
                        "dashboard_text":   format_dashboard_line("INDENTATION", rel, i, "fix the indentation"),
                    })
                    break
    return failures


# ─── Strategy D: parse test_results.json ─────────────────────────────────────
_TYPE_MAP = {
    "SYNTAX":     "SYNTAX",
    "IMPORT":     "IMPORT",
    "LINTING":    "LINTING",
    "TYPE_ERROR": "TYPE_ERROR",
    "LOGIC":      "LOGIC",
    "INDENTATION":"INDENTATION",
    "UNKNOWN":    "LOGIC",  # default fallback
}

def classify_from_test_results(path: str, repo_path: str) -> list:
    """Convert failures from run_tests_in_sandbox output → Failure schema."""
    try:
        data = json.loads(Path(path).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []

    failures = []
    for f in data.get("failures", []):
        raw_type  = f.get("error_type", "UNKNOWN")
        bug_type  = _TYPE_MAP.get(raw_type, "LOGIC")
        file      = f.get("file", "unknown")
        line      = f.get("line", 0)
        msg       = f.get("message", "")
        rule      = f.get("rule", raw_type)
        short     = _short_explanation(rule, msg)
        failures.append({
            "bug_type":         bug_type,
            "file":             file,
            "line":             line,
            "col":              0,
            "message":          msg,
            "original_message": msg,
            "rule":             rule,
            "dashboard_text":   format_dashboard_line(bug_type, file, line, short),
        })
    return failures


# ─── Deduplication ────────────────────────────────────────────────────────────
def deduplicate(failures: list) -> list:
    """
    Remove duplicate (file, line, bug_type) entries.
    Priority: SYNTAX > LINTING > others.
    """
    priority = {"SYNTAX": 0, "LINTING": 1, "IMPORT": 2, "TYPE_ERROR": 3,
                "LOGIC": 4, "INDENTATION": 5}
    seen: dict[tuple, dict] = {}
    for f in sorted(failures, key=lambda x: priority.get(x["bug_type"], 9)):
        # Use (file, line) — one entry per location, highest priority wins
        key = (f["file"], f["line"])
        if key not in seen:
            seen[key] = f
    return list(seen.values())


# ─── Public API ───────────────────────────────────────────────────────────────
def classify(repo_path: str, test_results_path: str | None = None) -> list:
    """Run all classification strategies and return deduplicated failure list."""
    failures: list = []
    failures += classify_with_ast(repo_path)          # SYNTAX first
    failures += classify_with_ruff(repo_path)         # LINTING second
    failures += classify_indentation(repo_path)       # INDENTATION third
    if test_results_path and Path(test_results_path).exists():
        failures += classify_from_test_results(test_results_path, repo_path)
    return deduplicate(failures)


def main():
    parser = argparse.ArgumentParser(description="CI Healing Agent — Failure Classifier")
    parser.add_argument("--repo",         default=".", help="Path to target repository")
    parser.add_argument("--test-results", help="Path to test_results.json (optional)")
    parser.add_argument("--output",       help="Write classified failures to JSON file")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    failures = classify(args.repo, args.test_results)

    if args.verbose or not args.output:
        for f in failures:
            print(f"  [{f['bug_type']}] {f['dashboard_text']}")
        print(f"\n[classifier] Total: {len(failures)} failure(s)")

    if args.output:
        Path(args.output).write_text(json.dumps(failures, indent=2))
        print(f"[classifier] written → {args.output}")


if __name__ == "__main__":
    main()
