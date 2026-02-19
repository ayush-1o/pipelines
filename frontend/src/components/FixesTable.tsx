import React, { useState } from 'react';
import type { Failure, BugType } from '../types';
import DiffViewer from './DiffViewer';

interface Props {
    failures: Failure[];
}

const BUG_BADGE_CLASS: Record<BugType, string> = {
    LINTING: 'badge-linting',
    SYNTAX: 'badge-syntax',
    IMPORT: 'badge-import',
    TYPE_ERROR: 'badge-type-error',
    LOGIC: 'badge-logic',
    INDENTATION: 'badge-indentation',
};

export default function FixesTable({ failures }: Props) {
    const [selected, setSelected] = useState<Failure | null>(null);

    if (failures.length === 0) {
        return (
            <div className="card">
                <div className="card-header">
                    <span className="card-title"><span className="card-title-icon">🔧</span> Fixes Applied</span>
                </div>
                <div className="card-body">
                    <div className="empty-state">
                        <div className="empty-state-icon">✨</div>
                        <div className="empty-state-title">No Patches Needed</div>
                        <div className="empty-state-sub">The repository is clean — no actionable bugs detected.</div>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <>
            <div className="card full-width">
                <div className="card-header">
                    <span className="card-title">
                        <span className="card-title-icon">🔧</span> Fixes Applied
                    </span>
                    <span className="badge badge-running">{failures.length} total</span>
                </div>
                <div className="card-body">
                    <div className="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>File</th>
                                    <th>Bug Type</th>
                                    <th>Line</th>
                                    <th>Commit Message</th>
                                    <th>Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {failures.map((f, i) => (
                                    <tr
                                        key={i}
                                        className="clickable"
                                        onClick={() => f.diff ? setSelected(f) : undefined}
                                        title={f.diff ? 'Click to view diff' : undefined}
                                    >
                                        <td className="file-cell">{f.file}</td>
                                        <td>
                                            <span className={`badge ${BUG_BADGE_CLASS[f.bug_type] ?? 'badge-running'}`}>
                                                {f.bug_type}
                                            </span>
                                        </td>
                                        <td style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.8rem' }}>
                                            {f.line}
                                        </td>
                                        <td className="commit-cell" title={f.commit_message}>
                                            {f.commit_message}
                                        </td>
                                        <td>
                                            {f.status === 'Applied'
                                                ? <span className="status-applied" title="Fixed">✓</span>
                                                : <span className="status-failed" title={f.status}>✗</span>
                                            }
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                    {failures.some(f => f.diff) && (
                        <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
                            💡 Click a row to view the unified diff
                        </p>
                    )}
                </div>
            </div>

            {selected && (
                <DiffViewer failure={selected} onClose={() => setSelected(null)} />
            )}
        </>
    );
}
