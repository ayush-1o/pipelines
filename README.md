# ⚡ CI/CD Healing Agent — RIFT 2026

> **Fully autonomous bug-detection and auto-fix pipeline** · Multi-agent · Python · React · FastAPI

[![RIFT 2026](https://img.shields.io/badge/RIFT-2026-blueviolet)](https://github.com/ayush-1o/pipelines)
[![Status](https://img.shields.io/badge/status-ready-brightgreen)](https://github.com/ayush-1o/pipelines)

---

## 🚀 What it does

Clones any repository → runs tests → classifies failures → generates patches → applies fixes → reports results. **Zero human intervention required.**

```
Clone → Analyze → Test → Classify → Patch → Validate → Commit → CI Poll → Report
```

| Capability | Detail |
|---|---|
| **Bug types** | `SYNTAX` `LINTING` `IMPORT` `TYPE_ERROR` `LOGIC` `INDENTATION` |
| **Fix strategy** | Unified diff patches, AST-validated |
| **Branch format** | `TEAMNAME_LEADERNAME_AI_Fix` |
| **Commit format** | `[AI-AGENT] BUGTYPE: file line N — description` |
| **Output** | `results.json` (exact judge schema) |
| **Sandbox** | Docker isolated or `--dry-run` fallback |

---

## 🛠 Architecture

```
orchestrator.py          ← 13-agent coordinator
├── RepoCloner           ← git clone / local copy
├── Analyzer             ← detect pytest/jest/go test
├── TestRunner           ← Docker sandbox or dry-run
├── FailureClassifier    ← AST + Ruff analysis
├── PatchGenerator       ← synthesize unified diffs
├── FixValidator         ← AST-validate each patch
├── CommitManager        ← apply fixes to working copy
├── CIPoller             ← check CI status per iteration
├── DocumentationGenerator ← judge-format output lines
└── Reporter             ← emit results.json

api_server.py            ← FastAPI backend
├── POST /api/run        ← trigger pipeline
├── GET  /api/results/{id} ← fetch results
├── GET  /api/status     ← SSE live log stream
└── GET  /api/health     ← health check

frontend/                ← React + TypeScript dashboard
├── InputSection         ← repo URL, team, branch preview
├── RunSummaryCard       ← PASSED / FAILED / CLEAN badge
├── ScorePanel           ← score breakdown + progress bar
├── FixesTable           ← fixes with diff modal
├── CITimeline           ← iteration history
└── AgentLog             ← live SSE stream
```

---

## ⚡ Quick Start

### 1. Backend
```bash
git clone https://github.com/ayush-1o/pipelines.git
cd pipelines
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python api_server.py          # → http://localhost:8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev                   # → http://localhost:5173
```

### 3. CLI (no server)
```bash
python orchestrator.py \
  --repo /path/to/any/repo \
  --team "RIFT ORGANISERS" \
  --leader "Saiyam Kumar" \
  --output results.json
```

### 4. API
```bash
# Start a run
curl -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{"repo_url":"samples/python_buggy","team_name":"RIFT ORGANISERS","team_leader":"Saiyam Kumar"}'

# Get results
curl http://localhost:8000/api/results/latest
```

---

## 📁 Sample Repo

`samples/python_buggy/` contains intentional bugs for demo:
- `src/utils.py` — missing colon (SYNTAX), unused import (LINTING)
- `src/validator.py` — missing colon (SYNTAX)

Run against it to see the full healing pipeline in action.

---

## 📋 results.json Schema

```json
{
  "run_id": "RUN_XXXX",
  "repository_url": "...",
  "team_name": "RIFT ORGANISERS",
  "team_leader": "Saiyam Kumar",
  "branch_name": "RIFT_ORGANISERS_SAIYAM_KUMAR_AI_Fix",
  "failures": [
    {
      "file": "src/utils.py",
      "line": 12,
      "bug_type": "SYNTAX",
      "commit_message": "[AI-AGENT] SYNTAX: src/utils.py line 12 — add missing colon",
      "status": "Applied",
      "dashboard_text": "SYNTAX error in src/utils.py line 12 → Fix: add missing colon"
    }
  ],
  "ci_runs": [{ "iteration": 1, "status": "passed" }],
  "score": { "base": 100, "speed_bonus": 10, "efficiency_penalty": -5, "final": 105 },
  "final_ci_status": "PASSED"
}
```

---

## 🔑 Environment

Copy `.env.example` to `.env` and fill in:
```
TEAM_NAME=RIFT ORGANISERS
TEAM_LEADER=Saiyam Kumar
GITHUB_TOKEN=<optional, for private repos>
MAX_RETRIES=5
PORT=8000
```

---

## 👥 Team

**Team:** RIFT ORGANISERS · **Leader:** Saiyam Kumar · **Event:** RIFT 2026 Hackathon
