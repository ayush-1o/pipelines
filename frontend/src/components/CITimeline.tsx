import React from 'react';
import type { CIRun } from '../types';

interface Props {
    ciRuns: CIRun[];
    maxRetries: number;
}

function StatusBadge({ status }: { status: string }) {
    const up = status.toUpperCase();
    if (up === 'PASSED') return <span className="badge badge-passed">✓ PASSED</span>;
    if (up === 'CLEAN') return <span className="badge badge-clean">◎ CLEAN</span>;
    if (up === 'FAILED') return <span className="badge badge-failed">✗ FAILED</span>;
    return <span className="badge badge-running">{up}</span>;
}

function fmtTs(iso: string): string {
    try {
        return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
        return iso;
    }
}

export default function CITimeline({ ciRuns, maxRetries }: Props) {
    if (ciRuns.length === 0) {
        return (
            <div className="card">
                <div className="card-header">
                    <span className="card-title"><span className="card-title-icon">📡</span> CI Timeline</span>
                </div>
                <div className="card-body">
                    <div className="empty-state">
                        <div className="empty-state-icon">📡</div>
                        <div className="empty-state-title">No CI Runs Yet</div>
                        <div className="empty-state-sub">Run the agent to see CI iteration history</div>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">
                    <span className="card-title-icon">📡</span> CI Timeline
                </span>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: "'JetBrains Mono', monospace" }}>
                    {ciRuns.length}/{maxRetries}
                </span>
            </div>
            <div className="card-body">
                <div className="timeline-wrap">
                    {ciRuns.map((run) => (
                        <div className="timeline-item" key={run.iteration}>
                            <span className="timeline-num">#{run.iteration}</span>
                            <div className="timeline-info">
                                <StatusBadge status={run.status} />
                                <div className="timeline-summary">{run.summary}</div>
                                {run.logs_link && (
                                    <a
                                        href={run.logs_link}
                                        target="_blank"
                                        rel="noreferrer"
                                        style={{ fontSize: '0.7rem', color: 'var(--accent-cyan)' }}
                                    >
                                        View Logs ↗
                                    </a>
                                )}
                            </div>
                            <span className="timeline-time">{fmtTs(run.timestamp_iso)}</span>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
