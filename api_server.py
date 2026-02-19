#!/usr/bin/env python3
"""
api_server.py
=============
FastAPI backend for the CI/CD Healing Agent.

Endpoints:
  POST /api/run              — trigger the full autonomous pipeline
  GET  /api/results/{run_id} — fetch results for a specific run (or "latest")
  GET  /api/status           — SSE stream of agent progress
  GET  /api/health           — health check

Usage:
  pip install -r requirements.txt
  python api_server.py        # starts on port 8000
"""

import asyncio
import json
import os
import sys
import threading
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from branch_name_generator import generate_branch_name
from orchestrator          import Orchestrator

# ─── Setup ────────────────────────────────────────────────────────────────────
RUNS_DIR = SCRIPT_DIR / "runs"
RUNS_DIR.mkdir(exist_ok=True)

FRONTEND_PUBLIC = SCRIPT_DIR / "frontend" / "public"
FRONTEND_PUBLIC.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="CI/CD Healing Agent API",
    description="Autonomous bug-fixing agent for RIFT 2026",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Global state ─────────────────────────────────────────────────────────────
class AgentState:
    def __init__(self):
        self.running   = False
        self.logs: list[dict] = []
        self.results: Optional[dict] = None
        self.error: Optional[str] = None
        self._lock = threading.Lock()

    def add_log(self, step: int, total: int, message: str, status: str = "running"):
        with self._lock:
            self.logs.append({
                "step":      step,
                "total":     total,
                "message":   message,
                "status":    status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

    def reset(self):
        with self._lock:
            self.running = True
            self.logs    = []
            self.results = None
            self.error   = None

    def finish(self, results=None, error=None):
        with self._lock:
            self.running = False
            self.results = results
            self.error   = error


agent_state = AgentState()

# Keep last N results in memory (LRU-like cache)
_results_store: OrderedDict[str, dict] = OrderedDict()
_MAX_STORED = 50


def _store_results(run_id: str, data: dict):
    _results_store[run_id] = data
    _results_store["latest"] = data
    if len(_results_store) > _MAX_STORED + 1:
        _results_store.popitem(last=False)
    # Also write to disk + frontend/public
    (RUNS_DIR / f"{run_id}.json").write_text(json.dumps(data, indent=2))
    (FRONTEND_PUBLIC / "results.json").write_text(json.dumps(data, indent=2))


# ─── Request schema ───────────────────────────────────────────────────────────
class RunRequest(BaseModel):
    repo_url:    str
    team_name:   str = "RIFT ORGANISERS"
    team_leader: str = "Saiyam Kumar"
    max_retries: int = 5


# ─── Pipeline thread ──────────────────────────────────────────────────────────
TOTAL_STEPS = 10

def run_pipeline(req: RunRequest):
    step = 0

    def _log(agent: str, msg: str):
        nonlocal step
        step += 1
        agent_state.add_log(
            step    = min(step, TOTAL_STEPS),
            total   = TOTAL_STEPS,
            message = f"[{agent}] {msg}",
            status  = "done" if msg.startswith("✓") else "running",
        )

    try:
        branch = generate_branch_name(req.team_name, req.team_leader)
        _log("Orchestrator", f"Starting run — branch: {branch}")

        orch    = Orchestrator(
            repo_url    = req.repo_url,
            team_name   = req.team_name,
            team_leader = req.team_leader,
            max_retries = req.max_retries,
            log_fn      = _log,
        )
        results = orch.run()

        _store_results(results["run_id"], results)
        agent_state.finish(results=results)

    except Exception as e:
        agent_state.add_log(0, TOTAL_STEPS, f"❌ Error: {str(e)}", "error")
        agent_state.finish(error=str(e))


# ─── Endpoints ────────────────────────────────────────────────────────────────
@app.post("/api/run")
async def start_run(req: RunRequest):
    """Trigger the full autonomous healing pipeline."""
    if agent_state.running:
        raise HTTPException(status_code=409, detail="Agent is already running. Please wait.")

    agent_state.reset()
    t = threading.Thread(target=run_pipeline, args=(req,), daemon=True)
    t.start()
    return {
        "status":      "started",
        "branch_name": generate_branch_name(req.team_name, req.team_leader),
        "message":     "Agent pipeline started. Poll /api/status for live logs.",
    }


@app.get("/api/results/{run_id}")
async def get_results(run_id: str):
    """Fetch results for a specific run_id, or 'latest' for the most recent."""
    # 1. Check in-memory store
    if run_id in _results_store:
        return JSONResponse(content=_results_store[run_id])
    # 2. Check disk
    path = RUNS_DIR / f"{run_id}.json"
    if path.exists():
        return JSONResponse(content=json.loads(path.read_text()))
    # 3. Check frontend/public (legacy fallback)
    legacy = FRONTEND_PUBLIC / "results.json"
    if legacy.exists():
        data = json.loads(legacy.read_text())
        if run_id in ("latest", data.get("run_id", "")):
            return JSONResponse(content=data)
    raise HTTPException(status_code=404, detail=f"No results found for run_id: {run_id}")


@app.get("/api/results")
async def get_latest_results():
    """Return the most recent results.json."""
    if "latest" in _results_store:
        return JSONResponse(content=_results_store["latest"])
    legacy = FRONTEND_PUBLIC / "results.json"
    if legacy.exists():
        return JSONResponse(content=json.loads(legacy.read_text()))
    raise HTTPException(status_code=404, detail="No results available yet")


@app.get("/api/status")
async def stream_status():
    """SSE stream of agent progress logs."""
    async def event_generator():
        last_idx = 0
        while True:
            with agent_state._lock:
                logs    = agent_state.logs[last_idx:]
                running = agent_state.running
                results = agent_state.results
                error   = agent_state.error

            for log in logs:
                yield f"data: {json.dumps(log)}\n\n"
                last_idx += 1

            if not running:
                if results:
                    yield f"data: {json.dumps({'type': 'result', 'data': results})}\n\n"
                elif error:
                    yield f"data: {json.dumps({'type': 'error', 'message': error})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                break

            await asyncio.sleep(0.25)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "Connection":       "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/health")
async def health():
    return {
        "status":  "ok",
        "running": agent_state.running,
        "version": "2.0.0",
    }


@app.get("/api/branch")
async def branch_preview(team: str = "RIFT ORGANISERS", leader: str = "Saiyam Kumar"):
    """Preview the branch name that would be generated."""
    return {"branch_name": generate_branch_name(team, leader)}


# ─── Entry point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"🚀 CI/CD Healing Agent API → http://localhost:{port}")
    print(f"   Branch preview: GET /api/branch?team=RIFT+ORGANISERS&leader=Saiyam+Kumar")
    uvicorn.run(app, host="0.0.0.0", port=port)
