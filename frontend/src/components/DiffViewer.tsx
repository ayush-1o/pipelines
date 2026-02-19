import React, { useEffect } from 'react';
import type { Failure } from '../types';

interface Props {
    failure: Failure;
    onClose: () => void;
}

function renderDiff(diff: string | undefined) {
    if (!diff) return <div style={{ color: 'var(--text-muted)' }}>No diff available</div>;

    return (
        <div className="diff-pre">
            {diff.split('\n').map((line, i) => {
                let cls = 'diff-ctx';
                if (line.startsWith('+++') || line.startsWith('---')) cls = 'diff-hdr';
                else if (line.startsWith('@@')) cls = 'diff-hdr';
                else if (line.startsWith('+')) cls = 'diff-add';
                else if (line.startsWith('-')) cls = 'diff-del';
                return <span key={i} className={cls}>{line || '\u00A0'}</span>;
            })}
        </div>
    );
}

export default function DiffViewer({ failure, onClose }: Props) {
    // Close on Escape key
    useEffect(() => {
        const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
        window.addEventListener('keydown', handler);
        return () => window.removeEventListener('keydown', handler);
    }, [onClose]);

    return (
        <div className="modal-overlay" onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
            <div className="modal-box">
                <div className="modal-header">
                    <div>
                        <div className="modal-title">{failure.file}:{failure.line}</div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: 4 }}>
                            {failure.commit_message}
                        </div>
                    </div>
                    <button className="modal-close" onClick={onClose} aria-label="Close">✕</button>
                </div>

                <div className="modal-body">
                    {/* Meta row */}
                    <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
                        <span className={`badge badge-${failure.bug_type.toLowerCase().replace('_', '-')}`}>
                            {failure.bug_type}
                        </span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                            {failure.fix_description}
                        </span>
                        {failure.confidence !== undefined && (
                            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginLeft: 'auto' }}>
                                Confidence: {failure.confidence}%
                            </span>
                        )}
                    </div>

                    {/* Judge output line */}
                    {failure.dashboard_text && (
                        <div style={{
                            fontFamily: "'JetBrains Mono', monospace",
                            fontSize: '0.74rem',
                            color: 'var(--accent-cyan)',
                            background: 'rgba(0,212,255,0.06)',
                            border: '1px solid rgba(0,212,255,0.2)',
                            borderRadius: '6px',
                            padding: '0.6rem 0.875rem',
                            marginBottom: '1rem',
                        }}>
                            {failure.dashboard_text}
                        </div>
                    )}

                    {/* Diff */}
                    <div style={{
                        background: 'var(--bg-input)',
                        border: '1px solid var(--border)',
                        borderRadius: '8px',
                        padding: '1rem',
                        overflowX: 'auto',
                    }}>
                        {renderDiff(failure.diff)}
                    </div>
                </div>
            </div>
        </div>
    );
}
