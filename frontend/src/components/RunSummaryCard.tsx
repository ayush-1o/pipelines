import React from 'react';
import type { RunResults, CIStatus } from '../types';

interface Props {
    results: RunResults;
}

function CIBadge({ status }: { status: CIStatus }) {
    const cls = status === 'PASSED' ? 'badge-passed' : status === 'CLEAN' ? 'badge-clean' : 'badge-failed';
    const icon = status === 'PASSED' ? '✓' : status === 'CLEAN' ? '◎' : '✗';
    return (
        <span className={`badge ${cls}`} style={{ fontSize: '0.85rem', padding: '4px 14px' }}>
            {icon} {status}
        </span>
    );
}

export default function RunSummaryCard({ results }: Props) {
    const rows = [
        { key: 'Repository', val: results.repository_url },
        { key: 'Team', val: results.team_name },
        { key: 'Leader', val: results.team_leader },
        { key: 'Branch', val: results.branch_name },
        { key: 'Run ID', val: results.run_id },
        { key: 'Total Time', val: `${results.total_time_seconds}s` },
    ];

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">
                    <span className="card-title-icon">📊</span> Run Summary
                </span>
                <CIBadge status={results.final_ci_status} />
            </div>
            <div className="card-body">
                {rows.map(({ key, val }) => (
                    <div className="summary-row" key={key}>
                        <span className="summary-key">{key}</span>
                        <span className="summary-val" title={val}>{val}</span>
                    </div>
                ))}

                {/* Counts */}
                <div className="summary-stats-grid" style={{ marginTop: '1rem' }}>
                    <div className="score-item">
                        <div className="score-item-label">Failures Detected</div>
                        <div className="score-item-value neutral">{results.total_failures_detected}</div>
                    </div>
                    <div className="score-item">
                        <div className="score-item-label">Fixes Applied</div>
                        <div className="score-item-value positive">{results.total_fixes_applied}</div>
                    </div>
                </div>
            </div>
        </div>
    );
}
