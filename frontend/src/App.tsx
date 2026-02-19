import React, { useState, useRef, useCallback } from 'react';
import './index.css';
import type { RunResults, LogEntry } from './types';
import InputSection from './components/InputSection';
import RunSummaryCard from './components/RunSummaryCard';
import ScorePanel from './components/ScorePanel';
import FixesTable from './components/FixesTable';
import CITimeline from './components/CITimeline';
import AgentLog from './components/AgentLog';

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export default function App() {
    const [running, setRunning] = useState(false);
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [results, setResults] = useState<RunResults | null>(null);
    const [error, setError] = useState<string | null>(null);
    const esRef = useRef<EventSource | null>(null);

    const startRun = useCallback(async (repoUrl: string, teamName: string, teamLeader: string) => {
        // Close any existing SSE connection
        esRef.current?.close();
        setRunning(true);
        setLogs([]);
        setResults(null);
        setError(null);

        try {
            const res = await fetch(`${API_BASE}/api/run`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ repo_url: repoUrl, team_name: teamName, team_leader: teamLeader }),
            });

            if (!res.ok) {
                const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
                throw new Error(err.detail ?? `HTTP ${res.status}`);
            }

            // Connect SSE stream
            const es = new EventSource(`${API_BASE}/api/status`);
            esRef.current = es;

            es.onmessage = (evt) => {
                try {
                    const data = JSON.parse(evt.data);
                    if (data.type === 'done') {
                        es.close();
                        setRunning(false);
                    } else if (data.type === 'result') {
                        setResults(data.data as RunResults);
                        es.close();
                        setRunning(false);
                    } else if (data.type === 'error') {
                        setError(data.message ?? 'An error occurred');
                        es.close();
                        setRunning(false);
                    } else {
                        // Normal log entry
                        setLogs((prev) => [...prev, data as LogEntry]);
                    }
                } catch {
                    // ignore parse errors
                }
            };

            es.onerror = () => {
                // SSE closed — fetch results manually
                es.close();
                setRunning(false);
                fetch(`${API_BASE}/api/results/latest`)
                    .then((r) => r.ok ? r.json() : null)
                    .then((data) => { if (data) setResults(data); })
                    .catch(() => { });
            };
        } catch (e: any) {
            setError(e.message ?? 'Failed to connect to API');
            setRunning(false);
        }
    }, []);

    return (
        <div className="app">
            {/* Header */}
            <header className="app-header">
                <div className="header-brand">
                    <div className="header-logo">⚡</div>
                    <div>
                        <div className="header-title">CI/CD Healing Agent</div>
                    </div>
                    <span className="header-badge">RIFT 2026</span>
                </div>
                <div className="header-meta">
                    <div className="header-dot" />
                    <span>Multi-Agent Pipeline v2.0</span>
                </div>
            </header>

            <main className="app-main">
                {/* Input Section */}
                <InputSection onRun={startRun} running={running} />

                {/* Agent Live Log */}
                {(running || logs.length > 0) && (
                    <AgentLog logs={logs} running={running} />
                )}

                {/* Error banner */}
                {error && (
                    <div className="card" style={{ borderColor: 'var(--accent-red)', padding: '1rem 1.5rem' }}>
                        <span style={{ color: 'var(--accent-red)', fontWeight: 700 }}>❌ Error: </span>
                        <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{error}</span>
                    </div>
                )}

                {/* Results dashboard */}
                {results && (
                    <>
                        <div className="dashboard-grid">
                            <RunSummaryCard results={results} />
                            <ScorePanel score={results.score} totalTime={results.total_time_seconds} />
                        </div>

                        <FixesTable failures={results.failures} />

                        <div className="dashboard-grid">
                            <CITimeline ciRuns={results.ci_runs} maxRetries={5} />
                            {/* Judge Output Card */}
                            <div className="card">
                                <div className="card-header">
                                    <span className="card-title">
                                        <span className="card-title-icon">📋</span> Judge Output
                                    </span>
                                </div>
                                <div className="card-body">
                                    {results.failures.length === 0 ? (
                                        <div className="empty-state">
                                            <div className="empty-state-icon">✨</div>
                                            <div className="empty-state-title">No Judge Output</div>
                                            <div className="empty-state-sub">No failures detected</div>
                                        </div>
                                    ) : (
                                        <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.73rem', lineHeight: 1.8 }}>
                                            {results.failures.map((f, i) => (
                                                <div key={i} style={{ marginBottom: '0.75rem' }}>
                                                    <div style={{ color: 'var(--text-secondary)' }}>
                                                        {f.file} — Line {f.line}: {f.original_message}
                                                    </div>
                                                    <div style={{ color: 'var(--accent-cyan)' }}>
                                                        {f.dashboard_text}
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    </>
                )}
            </main>

            {/* Footer */}
            <footer style={{
                textAlign: 'center',
                padding: '1.5rem',
                color: 'var(--text-muted)',
                fontSize: '0.72rem',
                borderTop: '1px solid var(--border)',
            }}>
                CI/CD Healing Agent • RIFT 2026 • Team: RIFT ORGANISERS • Leader: Saiyam Kumar
            </footer>
        </div>
    );
}
