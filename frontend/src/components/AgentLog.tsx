import React, { useEffect, useRef } from 'react';
import type { LogEntry } from '../types';

interface Props {
    logs: LogEntry[];
    running: boolean;
}

export default function AgentLog({ logs, running }: Props) {
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    const total = logs[logs.length - 1]?.total ?? 10;
    const current = logs.filter(l => l.status === 'done').length;

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">
                    <span className="card-title-icon">🤖</span> Agent Log
                </span>
                {running && (
                    <span className="badge badge-running">
                        <div className="spinner" style={{ width: 10, height: 10, borderWidth: 1.5 }} />
                        Running
                    </span>
                )}
            </div>
            <div className="card-body">
                {/* Step dots */}
                <div className="step-progress">
                    <span>Step {current}/{total}</span>
                    <div className="step-dots">
                        {Array.from({ length: total }).map((_, i) => (
                            <div
                                key={i}
                                className={`step-dot ${i < current ? 'complete' : i === current && running ? 'active' : ''}`}
                            />
                        ))}
                    </div>
                </div>

                <div className="agent-log-wrap">
                    {logs.map((log, i) => (
                        <div key={i} className={`log-entry ${log.status}`}>
                            <span className="log-step">{log.step}/{log.total}</span>
                            <span className={`log-msg ${log.status}`}>{log.message}</span>
                        </div>
                    ))}
                    {running && logs.length === 0 && (
                        <div className="log-entry running">
                            <span className="log-step">…</span>
                            <span className="log-msg">Initializing pipeline…</span>
                        </div>
                    )}
                    <div ref={bottomRef} />
                </div>
            </div>
        </div>
    );
}
