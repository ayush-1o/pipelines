import React from 'react';
import type { Score } from '../types';

interface Props {
    score: Score;
    totalTime: number;
}

export default function ScorePanel({ score, totalTime }: Props) {
    const pct = Math.min(100, Math.max(0, (score.final / 120) * 100));

    return (
        <div className="card">
            <div className="card-header">
                <span className="card-title">
                    <span className="card-title-icon">🏆</span> Score Panel
                </span>
                <span
                    className="badge"
                    style={{
                        background: 'rgba(0,212,255,0.1)',
                        border: '1px solid rgba(0,212,255,0.3)',
                        color: 'var(--accent-cyan)',
                        fontSize: '0.7rem',
                    }}
                >
                    {totalTime}s
                </span>
            </div>
            <div className="card-body">
                {/* Big final score */}
                <div className="score-final-display">
                    <div className="score-final-number">{score.final}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 4 }}>
                        Final Score
                    </div>
                </div>

                {/* Breakdown */}
                <div className="score-breakdown">
                    <div className="score-item">
                        <div className="score-item-label">Base</div>
                        <div className="score-item-value neutral">{score.base}</div>
                    </div>
                    <div className="score-item">
                        <div className="score-item-label">Speed Bonus</div>
                        <div className={`score-item-value ${score.speed_bonus > 0 ? 'positive' : 'neutral'}`}>
                            {score.speed_bonus > 0 ? '+' : ''}{score.speed_bonus}
                        </div>
                    </div>
                    <div className="score-item">
                        <div className="score-item-label">Efficiency</div>
                        <div className={`score-item-value ${score.efficiency_penalty < 0 ? 'negative' : 'neutral'}`}>
                            {score.efficiency_penalty}
                        </div>
                    </div>
                </div>

                {/* Progress bar */}
                <div className="progress-bar-wrap">
                    <div
                        className="progress-bar-fill"
                        style={{ width: `${pct}%` }}
                    />
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: 6, textAlign: 'right' }}>
                    {score.final} / 120 max
                </div>
            </div>
        </div>
    );
}
