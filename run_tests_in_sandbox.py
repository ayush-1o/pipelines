#!/usr/bin/env python3
"""
run_tests_in_sandbox.py
=======================
Two modes:

OUTER mode (host):
  → Checks if Docker daemon is running
  → Builds 'ci-sandbox' image if needed
  → Spins container with repo bind-mounted, network disabled
  → Writes test_results.json
  → Falls back to --dry-run mock if Docker unavailable

INNER mode (container entrypoint):
  → Installs repo requirements
  → Runs pytest with --json-report
  → Writes test_results.json

Flags:
  --dry-run   Skip Docker, write deterministic mock results
  --no-build  Skip auto-build (use existing image)
  --inner     Run in container entrypoint mode
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
IMAGE_NAME = "ci-sandbox"


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()

def _run_id() -> str:
    return f"RUN_{uuid.uuid4().hex[:8].upper()}"


# ─── Inner mode (runs inside Docker container) ────────────────────────────────
def run_inner(repo_path: str, output_path: str) -> None:
    repo   = Path(repo_path)
    run_id = os.environ.get("RUN_ID", _run_id())
    out    = Path(output_path)

    print(f"[sandbox:inner] run_id={run_id}")
    print(f"[sandbox:inner] repo={repo_path}")

    # Install requirements
    req_txt = repo / "requirements.txt"
    if req_txt.exists():
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "-r", str(req_txt)],
            cwd=str(repo), check=False,
        )

    pyproject = repo / "pyproject.toml"
    if pyproject.exists():
        content = pyproject.read_text()
        if "[project]" in content or "[tool.poetry]" in content:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-q", "-e", "."],
                cwd=str(repo), check=False,
            )

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{repo_path}:{env.get('PYTHONPATH', '')}"

    result = subprocess.run(
        [
            sys.executable, "-m", "pytest",
            "--tb=short", "--no-header", "-q",
            "--json-report", f"--json-report-file={str(out)}",
        ],
        cwd=str(repo),
        capture_output=True,
        text=True,
        env=env,
    )

    print(result.stdout[-2000:] if len(result.stdout) > 2000 else result.stdout)
    if result.stderr:
        print(result.stderr[-1000:])

    if out.exists():
        data = json.loads(out.read_text())
        data["run_id"]    = run_id
        data["timestamp"] = _ts()
        data["exit_code"] = result.returncode
        data["failures"]  = _extract_failures(data, str(repo))
        out.write_text(json.dumps(data, indent=2))
    else:
        failures = _parse_pytest_text(result.stdout + result.stderr, str(repo))
        out.write_text(json.dumps({
            "run_id":    run_id,
            "timestamp": _ts(),
            "framework": "pytest",
            "exit_code": result.returncode,
            "stdout":    result.stdout[-3000:],
            "stderr":    result.stderr[-1000:],
            "failures":  failures,
        }, indent=2))

    print(f"[sandbox:inner] results → {output_path}")
    sys.exit(0)


def _parse_pytest_text(text: str, repo_path: str) -> list:
    import re
    failures = []
    for m in re.finditer(r"FAILED\s+([\w/\-\.]+\.py)::([\w]+)\s*-\s*(.*)", text):
        failures.append({"test": f"{m.group(1)}::{m.group(2)}",
                         "file": m.group(1), "line": 0,
                         "error_type": "UNKNOWN", "message": m.group(3).strip()})
    for m in re.finditer(r'File "(.+?)", line (\d+).*?SyntaxError: (.+)', text, re.DOTALL):
        rel = os.path.relpath(m.group(1), repo_path) if repo_path else m.group(1)
        failures.append({"test": "COLLECTION", "file": rel, "line": int(m.group(2)),
                         "error_type": "SYNTAX", "message": m.group(3).strip()})
    return failures


def _extract_failures(report: dict, repo_path: str) -> list:
    failures = []
    for test in report.get("tests", []):
        if test.get("outcome") not in ("failed", "error"):
            continue
        call     = test.get("call") or test.get("setup") or {}
        longrepr = str(call.get("longrepr", ""))
        nodeid   = test.get("nodeid", "")
        file     = nodeid.split("::")[0] if nodeid else ""
        failures.append({
            "test":       nodeid,
            "file":       file,
            "line":       0,
            "error_type": _guess_error_type(longrepr),
            "message":    longrepr[:500],
        })
    return failures


def _guess_error_type(msg: str) -> str:
    if "SyntaxError" in msg or "syntax" in msg.lower():
        return "SYNTAX"
    if "ImportError" in msg or "ModuleNotFound" in msg:
        return "IMPORT"
    if "F401" in msg or "unused import" in msg.lower():
        return "LINTING"
    if "TypeError" in msg:
        return "TYPE_ERROR"
    return "LOGIC"


# ─── Docker helpers ───────────────────────────────────────────────────────────
def docker_running() -> bool:
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0

def image_exists(name: str) -> bool:
    return subprocess.run(["docker", "image", "inspect", name],
                          capture_output=True).returncode == 0

def build_image(tag: str) -> bool:
    print(f"[docker] Building '{tag}' …")
    r = subprocess.run(
        ["docker", "build", "-t", tag, "-f", "Dockerfile.sandbox", "."],
        cwd=str(SCRIPT_DIR),
    )
    return r.returncode == 0


# ─── Outer mode (runs on host) ────────────────────────────────────────────────
def run_outer(repo: str, output: str, dry_run: bool = False, no_build: bool = False) -> None:
    repo_abs   = str(Path(repo).resolve())
    output_abs = str(Path(output).resolve())
    Path(output_abs).parent.mkdir(parents=True, exist_ok=True)
    rid = _run_id()

    print(f"[outer] run_id={rid}  repo={repo_abs}")

    if dry_run:
        print("[outer] DRY-RUN: writing mock test_results.json")
        _write_mock(output_abs, rid, repo_abs)
        return

    if not docker_running():
        print("[outer] ⚠️  Docker not running — mock fallback")
        _write_mock(output_abs, rid, repo_abs)
        return

    if not no_build and not image_exists(IMAGE_NAME):
        if not build_image(IMAGE_NAME):
            print("[outer] ❌ Image build failed — mock fallback")
            _write_mock(output_abs, rid, repo_abs)
            return

    container_out = "/workspace/test_results.json"
    cmd = [
        "docker", "run", "--rm",
        "--network=none",
        "--memory=512m",
        "--cpus=1",
        "-v", f"{repo_abs}:/workspace",
        "-e", f"RUN_ID={rid}",
        IMAGE_NAME,
        "--inner", "--repo", "/workspace", "--output", container_out,
    ]
    print(f"[outer] docker run: {' '.join(cmd)}")
    subprocess.run(cmd)

    result_in_repo = Path(repo_abs) / "test_results.json"
    if result_in_repo.exists():
        shutil.copy(str(result_in_repo), output_abs)
        result_in_repo.unlink()
        print(f"[outer] ✅ results → {output_abs}")
    else:
        print("[outer] ⚠️  Container didn't write results — mock fallback")
        _write_mock(output_abs, rid, repo_abs)


def _write_mock(output_path: str, run_id: str, repo_path: str) -> None:
    """Deterministic mock for demo/dry-run mode."""
    data = {
        "run_id":    run_id,
        "timestamp": _ts(),
        "framework": "pytest",
        "exit_code": 1,
        "stdout":    "",
        "stderr":    "SyntaxError: expected ':'",
        "failures":  [
            {"test": "COLLECTION", "file": "src/utils.py",
             "line": 15, "error_type": "SYNTAX",    "message": "expected ':'"},
            {"test": "COLLECTION", "file": "src/utils.py",
             "line": 6,  "error_type": "LINTING",   "message": "F401 'os' imported but unused"},
            {"test": "COLLECTION", "file": "src/validator.py",
             "line": 8,  "error_type": "SYNTAX",    "message": "expected ':'"},
        ],
    }
    Path(output_path).write_text(json.dumps(data, indent=2))
    print(f"[mock] wrote test_results.json → {output_path}")


# ─── Entry point ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="CI Healing Agent — Sandbox Runner")
    parser.add_argument("--inner",    action="store_true")
    parser.add_argument("--repo",     default=".")
    parser.add_argument("--output",   default="test_results.json")
    parser.add_argument("--dry-run",  action="store_true")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()

    if args.inner:
        run_inner(args.repo, args.output)
    else:
        run_outer(args.repo, args.output, dry_run=args.dry_run, no_build=args.no_build)


if __name__ == "__main__":
    main()
