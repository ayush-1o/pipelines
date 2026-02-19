#!/usr/bin/env python3
"""
synthesize_fix.py
=================
Given a classified Failure dict, synthesizes a minimal patch (unified diff) and
produces commit metadata following the exact [AI-AGENT] format required.

Strategies:
  LINTING / F401  → remove unused import using ruff --fix or pure AST removal
  LINTING / E302  → insert missing blank lines before function/class
  LINTING / W291  → strip trailing whitespace from flagged line
  LINTING / E303  → reduce to max 2 consecutive blank lines
  SYNTAX          → insert ':' at end of def/class/if/for/while/with line
  INDENTATION     → replace tabs with 4-space indentation (conservative)

Usage:
  python synthesize_fix.py --repo <path> --failures <classified.json> [--output-dir <dir>]
"""

import argparse
import ast
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from failure_classifier import format_dashboard_line, RULE_EXPLANATIONS, _short_explanation


# ─── Confidence scoring ───────────────────────────────────────────────────────
def compute_confidence(bug_type: str, rule: str, lines_changed: int) -> int:
    """Heuristic confidence 0–100. ≥50 → auto-apply; <50 → Escalated."""
    if bug_type == "LINTING" and rule == "F401":
        base = 92
    elif bug_type == "LINTING" and rule in ("W291", "W293", "W292"):
        base = 95
    elif bug_type == "LINTING" and rule == "E302":
        base = 85
    elif bug_type == "LINTING" and rule == "E303":
        base = 85
    elif bug_type == "SYNTAX":
        base = 82
    elif bug_type == "INDENTATION":
        base = 75
    elif bug_type == "LINTING":
        base = 70
    else:
        base = 50

    if lines_changed > 10:
        base -= 20
    elif lines_changed > 5:
        base -= 10

    return max(0, min(100, base))


# ─── Strategy: remove unused import (LINTING / F401) ─────────────────────────
def fix_unused_import_ruff(repo_path: str, rel_file: str) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    # Write temp copy, run ruff --fix on it
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(original)
        tmp_path = tmp.name
    try:
        r = subprocess.run(
            ["ruff", "check", "--fix", "--select=F401,F811", "--no-cache", tmp_path],
            capture_output=True, text=True,
        )
        fixed = Path(tmp_path).read_text(encoding="utf-8")
        return original, fixed
    except FileNotFoundError:
        return fix_unused_import_ast(original)
    finally:
        os.unlink(tmp_path)


def fix_unused_import_ast(source: str) -> tuple[str, str]:
    """Pure-Python fallback: remove simple `import X` if X not used in code."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return source, source

    used_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used_names.add(node.id)
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            used_names.add(node.value.id)

    lines = source.splitlines(keepends=True)
    new_lines = []
    for line in lines:
        m = re.match(r"^import\s+(\w+)\s*(?:#.*)?$", line.rstrip())
        if m and m.group(1) not in used_names:
            continue  # drop unused import
        new_lines.append(line)
    return source, "".join(new_lines)


# ─── Strategy: insert missing colon (SYNTAX) ─────────────────────────────────
def fix_missing_colon(repo_path: str, rel_file: str, line_no: int) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    lines    = original.splitlines(keepends=True)

    STRUCT_RE = re.compile(
        r"^\s*(def |class |if |elif |else\b|for |while |with |try\b|except\b|finally\b)"
    )
    for offset in (0, -1, 1, -2, 2):
        idx = line_no - 1 + offset
        if not (0 <= idx < len(lines)):
            continue
        stripped = lines[idx].rstrip()
        if not STRUCT_RE.match(stripped) or stripped.endswith("\\"):
            continue
        # Split off inline comment
        cm = re.search(r"(\s*#.*)$", stripped)
        code_part    = stripped[:cm.start()] if cm else stripped
        comment_part = cm.group(0) if cm else ""
        if code_part.rstrip().endswith(":"):
            continue
        new_line   = code_part.rstrip() + ":" + comment_part + "\n"
        new_lines  = list(lines)
        new_lines[idx] = new_line
        return original, "".join(new_lines)
    return original, original


# ─── Strategy: add blank lines (LINTING / E302) ───────────────────────────────
def fix_missing_blank_lines(repo_path: str, rel_file: str, line_no: int) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    lines    = original.splitlines(keepends=True)
    idx      = line_no - 1  # 0-indexed
    if idx <= 0 or idx >= len(lines):
        return original, original
    # Count existing blank lines before this line
    blanks = 0
    j = idx - 1
    while j >= 0 and lines[j].strip() == "":
        blanks += 1
        j -= 1
    needed = 2 - blanks
    if needed <= 0:
        return original, original
    new_lines = lines[:idx] + ["\n"] * needed + lines[idx:]
    return original, "".join(new_lines)


# ─── Strategy: remove trailing whitespace (LINTING / W291/W293) ──────────────
def fix_trailing_whitespace(repo_path: str, rel_file: str) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    fixed    = "\n".join(l.rstrip() for l in original.splitlines())
    if not original.endswith("\n"):
        pass
    else:
        fixed += "\n"
    return original, fixed


# ─── Strategy: reduce extra blank lines (LINTING / E303) ─────────────────────
def fix_extra_blank_lines(repo_path: str, rel_file: str) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    lines    = original.splitlines(keepends=True)
    new_lines = []
    blanks = 0
    for line in lines:
        if line.strip() == "":
            blanks += 1
            if blanks <= 2:
                new_lines.append(line)
        else:
            blanks = 0
            new_lines.append(line)
    return original, "".join(new_lines)


# ─── Strategy: fix indentation (tabs → spaces) ───────────────────────────────
def fix_indentation(repo_path: str, rel_file: str) -> tuple[str, str] | None:
    abs_file = Path(repo_path) / rel_file
    if not abs_file.exists():
        return None
    original = abs_file.read_text(encoding="utf-8")
    fixed    = original.expandtabs(4)
    return original, fixed


# ─── Diff generation ─────────────────────────────────────────────────────────
def make_unified_diff(original: str, fixed: str, file_path: str) -> str:
    diff = difflib.unified_diff(
        original.splitlines(keepends=True),
        fixed.splitlines(keepends=True),
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
        lineterm="",
    )
    return "\n".join(diff)


# ─── Commit message generator ─────────────────────────────────────────────────
def make_commit_message(bug_type: str, rel_file: str, line: int, short: str) -> str:
    """Format: [AI-AGENT] BUGTYPE: file line X — short fix description"""
    return f"[AI-AGENT] {bug_type}: {rel_file} line {line} — {short}"


# ─── Main synthesizer ─────────────────────────────────────────────────────────
def synthesize_fix(failure: dict, repo_path: str) -> dict | None:
    """
    Given one Failure dict, returns a Fix dict or None if no strategy applies.
    """
    bug_type = failure["bug_type"]
    rel_file = failure["file"]
    line     = failure["line"]
    rule     = failure.get("rule", "")
    msg      = failure.get("message", "")
    short    = _short_explanation(rule, msg)

    result_pair: tuple[str, str] | None = None

    # Route to appropriate fix strategy
    if bug_type == "LINTING":
        if rule in ("F401", "F811"):
            result_pair = fix_unused_import_ruff(repo_path, rel_file)
        elif rule in ("W291", "W293", "W292"):
            result_pair = fix_trailing_whitespace(repo_path, rel_file)
        elif rule == "E302":
            result_pair = fix_missing_blank_lines(repo_path, rel_file, line)
        elif rule == "E303":
            result_pair = fix_extra_blank_lines(repo_path, rel_file)
        else:
            # Try ruff --fix as catch-all for linting
            result_pair = fix_unused_import_ruff(repo_path, rel_file)
    elif bug_type == "SYNTAX":
        result_pair = fix_missing_colon(repo_path, rel_file, line)
    elif bug_type == "INDENTATION":
        result_pair = fix_indentation(repo_path, rel_file)

    if result_pair is None:
        return None

    original, fixed = result_pair
    if original == fixed:
        return None  # no change produced

    diff = make_unified_diff(original, fixed, rel_file)
    lines_changed = sum(
        1 for l in diff.splitlines()
        if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))
    )
    confidence = compute_confidence(bug_type, rule, lines_changed)
    commit_msg = make_commit_message(bug_type, rel_file, line, short)

    return {
        "bug_type":        bug_type,
        "file":            rel_file,
        "line":            line,
        "rule":            rule,
        "diff":            diff,
        "original_source": original,
        "fixed_source":    fixed,
        "commit_message":  commit_msg,
        "dashboard_text":  format_dashboard_line(bug_type, rel_file, line, short),
        "fix_description": short,
        "confidence":      confidence,
        "status":          "Applied" if confidence >= 50 else "Escalated",
        "lines_changed":   lines_changed,
    }


def synthesize_all(failures: list, repo_path: str) -> list:
    fixes = []
    for f in failures:
        fix = synthesize_fix(f, repo_path)
        if fix:
            fixes.append(fix)
        else:
            print(f"[synthesizer] No strategy for {f['bug_type']} in {f['file']}:{f['line']}")
    return fixes


def main():
    parser = argparse.ArgumentParser(description="CI Healing Agent — Fix Synthesizer")
    parser.add_argument("--repo",         default=".", help="Path to target repository")
    parser.add_argument("--failures",     required=True, help="Path to classified failures JSON")
    parser.add_argument("--output-dir",   help="Directory to write fix JSON files")
    parser.add_argument("--dry-run",      action="store_true")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    failures = json.loads(Path(args.failures).read_text())
    fixes    = synthesize_all(failures, args.repo)

    for i, fix in enumerate(fixes):
        print(f"\n── Fix {i+1}: {fix['dashboard_text']}")
        print(f"   commit: {fix['commit_message']}")
        print(f"   confidence={fix['confidence']}  status={fix['status']}")
        if args.verbose:
            print(fix["diff"])

    if args.output_dir:
        out = Path(args.output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "all_fixes.json").write_text(json.dumps(fixes, indent=2))
        print(f"\n[synthesizer] all_fixes.json → {out / 'all_fixes.json'}")

    print(f"\n[synthesizer] Total fixes synthesized: {len(fixes)}")


if __name__ == "__main__":
    main()
