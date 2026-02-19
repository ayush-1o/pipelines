#!/usr/bin/env python3
"""
apply_fixes.py
==============
Writes fixed source from all_fixes.json into a working repo copy.
Only applies fixes with status == "Applied".

Usage:
  python apply_fixes.py --fixes <all_fixes.json> --repo <path>
"""

import argparse
import json
import sys
from pathlib import Path


def apply_fixes(fixes_path: str, repo_path: str) -> list:
    """Write fixed source to the working repo. Returns list of applied fixes."""
    fixes   = json.loads(Path(fixes_path).read_text())
    applied = []
    for fix in fixes:
        if fix.get("status") != "Applied":
            print(f"[apply] SKIP {fix['file']} (status={fix.get('status')})")
            continue
        abs_file = Path(repo_path) / fix["file"]
        abs_file.parent.mkdir(parents=True, exist_ok=True)
        abs_file.write_text(fix["fixed_source"], encoding="utf-8")
        print(f"[apply] ✓ wrote fix → {fix['file']} ({fix['bug_type']} line {fix['line']})")
        applied.append(fix)
    print(f"[apply] {len(applied)}/{len(fixes)} fix(es) applied to working copy")
    return applied


def main():
    parser = argparse.ArgumentParser(description="Apply fixes from all_fixes.json")
    parser.add_argument("--fixes", required=True, help="Path to all_fixes.json")
    parser.add_argument("--repo",  required=True, help="Path to working repo")
    args = parser.parse_args()
    apply_fixes(args.fixes, args.repo)
    sys.exit(0)


if __name__ == "__main__":
    main()
