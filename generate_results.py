#!/usr/bin/env python3
"""
generate_results.py
===================
Assembles the final results.json matching the EXACT judging schema.

Usage:
  python generate_results.py --run-id RUN_XXXXX --repo <url> --branch <name>
    --fixes <all_fixes.json> --ci-status PASSED|FAILED|CLEAN --output results.json
"""

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


# ─── Score calculation ────────────────────────────────────────────────────────
def _score(start_iso: str, end_iso: str, patches: list) -> dict:
    try:
        elapsed = (
            datetime.fromisoformat(end_iso) -
            datetime.fromisoformat(start_iso)
        ).total_seconds()
    except Exception:
        elapsed = 0.0

    base               = 100
    speed_bonus        = 10 if elapsed < 300 else 0
    efficiency_penalty = -2 * max(0, len(patches) - 20)
    final              = base + speed_bonus + efficiency_penalty

    return {
        "base":               base,
        "speed_bonus":        speed_bonus,
        "efficiency_penalty": efficiency_penalty,
        "final":              final,
    }


# ─── Public API ───────────────────────────────────────────────────────────────
def build_results(
    run_id:      str,
    repo:        str,
    branch:      str,
    fixes:       list,
    ci_status:   str,
    ci_runs:     list | None = None,
    iteration:   int = 1,
    team_name:   str = "",
    team_leader: str = "",
    start_time:  str = "",
    retry_limit: int = 5,
) -> dict:
    now      = datetime.now(timezone.utc).isoformat()
    end_time = now
    if not start_time:
        start_time = now

    # Build failures array (exact judge schema)
    failures_out = []
    for fix in fixes:
        failures_out.append({
            "file":             fix.get("file", ""),
            "line":             fix.get("line", 0),
            "bug_type":         fix.get("bug_type", "UNKNOWN"),
            "original_message": fix.get("original_message", fix.get("message", "")),
            "fix_description":  fix.get("fix_description", fix.get("dashboard_text", "")),
            "commit_message":   fix.get("commit_message", ""),
            "status":           fix.get("status", "Applied"),
            "timestamp_iso":    now,
            "confidence":       fix.get("confidence", 0),
            "diff":             fix.get("diff", ""),
            "rule":             fix.get("rule", ""),
            "dashboard_text":   fix.get("dashboard_text", ""),
        })

    total_applied = sum(1 for f in fixes if f.get("status") == "Applied")
    elapsed_s     = (
        datetime.fromisoformat(end_time) -
        datetime.fromisoformat(start_time)
    ).total_seconds()

    # Build ci_runs array
    if ci_runs is None:
        ci_runs = [
            {
                "iteration":    iteration,
                "status":       ci_status.lower(),
                "timestamp_iso": now,
                "summary":      f"{total_applied}/{len(fixes)} fixes applied",
                "logs_link":    "",
            }
        ]

    score = _score(start_time, end_time, fixes)

    return {
        "run_id":                  run_id,
        "repository_url":          repo,
        "team_name":               team_name,
        "team_leader":             team_leader,
        "branch_name":             branch,
        "start_time_iso":          start_time,
        "end_time_iso":            end_time,
        "total_time_seconds":      round(elapsed_s, 2),
        "total_failures_detected": len(fixes),
        "total_fixes_applied":     total_applied,
        "failures":                failures_out,
        "ci_runs":                 ci_runs,
        "score":                   score,
        "final_ci_status":         ci_status,
        "schema_version":          "1.0",
    }


def main():
    parser = argparse.ArgumentParser(description="CI Healing Agent — Results Generator")
    parser.add_argument("--run-id",    help="Run ID (uuid generated if omitted)")
    parser.add_argument("--repo",      default=".", help="Repo URL or path")
    parser.add_argument("--branch",    default="UNKNOWN_AI_Fix")
    parser.add_argument("--fixes",     required=True, help="Path to all_fixes.json")
    parser.add_argument("--ci-status", default="PASSED",
                        choices=["PASSED", "FAILED", "CLEAN"])
    parser.add_argument("--iteration", type=int, default=1)
    parser.add_argument("--team-name",   default="")
    parser.add_argument("--team-leader", default="")
    parser.add_argument("--output",    required=True)
    args = parser.parse_args()

    run_id  = args.run_id or f"RUN_{uuid.uuid4().hex[:8].upper()}"
    fixes   = json.loads(Path(args.fixes).read_text())
    results = build_results(
        run_id      = run_id,
        repo        = args.repo,
        branch      = args.branch,
        fixes       = fixes,
        ci_status   = args.ci_status,
        iteration   = args.iteration,
        team_name   = args.team_name,
        team_leader = args.team_leader,
    )

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"[results] results.json → {out}")
    print(f"[results] run_id={run_id}  ci_status={args.ci_status}  patches={len(fixes)}")
    for i, p in enumerate(results["failures"]):
        print(f"[results] failure[{i}] dashboard_text = \"{p['dashboard_text']}\"")


if __name__ == "__main__":
    main()
