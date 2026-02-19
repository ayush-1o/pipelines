#!/usr/bin/env python3
"""
branch_name_generator.py
========================
Generates the exact branch name required by competition rules:
  TEAM_LEADER_NAME_AI_Fix  (UPPERCASE, spaces → underscores, ends with _AI_Fix)

Rules:
  - Uppercase everything
  - Replace spaces and hyphens with underscores
  - Strip non-alphanumeric/underscore characters
  - Collapse multiple underscores
  - Must end with _AI_Fix

Example:
  RIFT ORGANISERS + Saiyam Kumar → RIFT_ORGANISERS_SAIYAM_KUMAR_AI_Fix

Usage:
  python branch_name_generator.py --team "RIFT ORGANISERS" --leader "Saiyam Kumar"
"""

import argparse
import re
import sys


def generate_branch_name(team: str, leader: str) -> str:
    """
    Canonical branch name generator. Output is deterministic.

    Rules (FIXED — do not change):
      1. Uppercase everything
      2. Replace spaces and hyphens with underscores
      3. Strip non-alphanumeric/underscore characters
      4. Collapse multiple underscores
      5. Append _AI_Fix
    """
    def sanitize(s: str) -> str:
        s = s.upper()
        s = re.sub(r"[\s\-]+", "_", s)   # spaces/hyphens → _
        s = re.sub(r"[^\w]", "", s)       # remove special chars (non-word)
        s = re.sub(r"_+", "_", s)         # collapse multiple _
        s = s.strip("_")
        return s

    team_part = sanitize(team)
    leader_part = sanitize(leader)
    return f"{team_part}_{leader_part}_AI_Fix"


def main():
    # Support both positional args and named flags
    if len(sys.argv) >= 3 and not sys.argv[1].startswith("--"):
        team = sys.argv[1]
        leader = sys.argv[2]
    else:
        parser = argparse.ArgumentParser(description="Branch name generator for RIFT 2026")
        parser.add_argument("--team",   required=True, help='Team name, e.g. "RIFT ORGANISERS"')
        parser.add_argument("--leader", required=True, help='Leader name, e.g. "Saiyam Kumar"')
        args = parser.parse_args()
        team   = args.team
        leader = args.leader

    branch = generate_branch_name(team, leader)
    print(branch)


if __name__ == "__main__":
    main()
