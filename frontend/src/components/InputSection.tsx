import React, { useState } from 'react';

interface Props {
    onRun: (repoUrl: string, teamName: string, teamLeader: string) => void;
    running: boolean;
}

const BUGGY_SAMPLE_PATH = '/Users/ayush/Desktop/pipelines/samples/python_buggy';
const GITHUB_SAMPLE = 'https://github.com/nicholasgasior/gsfmt';
const DEFAULT_TEAM = 'RIFT ORGANISERS';
const DEFAULT_LEADER = 'Saiyam Kumar';

export default function InputSection({ onRun, running }: Props) {
    const [repoUrl, setRepoUrl] = useState('');
    const [teamName, setTeamName] = useState(DEFAULT_TEAM);
    const [teamLeader, setTeamLeader] = useState(DEFAULT_LEADER);
    const [branchPreview, setBranchPreview] = useState('RIFT_ORGANISERS_SAIYAM_KUMAR_AI_Fix');

    const makeBranch = (team: string, leader: string) => {
        const safe = (s: string) =>
            s.toUpperCase().replace(/[\s\-]+/g, '_').replace(/[^A-Z0-9_]/g, '').replace(/_+/g, '_').replace(/^_|_$/g, '');
        return `${safe(team)}_${safe(leader)}_AI_Fix`;
    };

    const handleTeamChange = (v: string) => {
        setTeamName(v);
        setBranchPreview(makeBranch(v, teamLeader));
    };

    const handleLeaderChange = (v: string) => {
        setTeamLeader(v);
        setBranchPreview(makeBranch(teamName, v));
    };

    const fillBuggy = () => {
        setRepoUrl(BUGGY_SAMPLE_PATH);
        setTeamName(DEFAULT_TEAM);
        setTeamLeader(DEFAULT_LEADER);
        setBranchPreview(makeBranch(DEFAULT_TEAM, DEFAULT_LEADER));
    };

    const fillGithub = () => {
        setRepoUrl(GITHUB_SAMPLE);
        setTeamName(DEFAULT_TEAM);
        setTeamLeader(DEFAULT_LEADER);
        setBranchPreview(makeBranch(DEFAULT_TEAM, DEFAULT_LEADER));
    };

    const handleRun = () => {
        if (!repoUrl.trim()) return;
        onRun(repoUrl.trim(), teamName.trim(), teamLeader.trim());
    };

    return (
        <section className="input-section">
            <h1 className="input-section-title">🤖 Autonomous CI/CD Healing Agent</h1>
            <p className="input-section-sub">
                Detects, classifies, and patches bugs automatically · RIFT 2026 Hackathon
            </p>

            <div className="input-grid">
                <div className="input-group">
                    <label className="input-label" htmlFor="repo-url">Repository URL or Path</label>
                    <input
                        id="repo-url"
                        className="input-field"
                        type="text"
                        placeholder="https://github.com/owner/repo  or  /path/to/local/repo"
                        value={repoUrl}
                        onChange={(e) => setRepoUrl(e.target.value)}
                        disabled={running}
                    />
                </div>
                <div className="input-group">
                    <label className="input-label" htmlFor="team-name">Team Name</label>
                    <input
                        id="team-name"
                        className="input-field"
                        type="text"
                        value={teamName}
                        onChange={(e) => handleTeamChange(e.target.value)}
                        disabled={running}
                    />
                </div>
                <div className="input-group">
                    <label className="input-label" htmlFor="team-leader">Team Leader</label>
                    <input
                        id="team-leader"
                        className="input-field"
                        type="text"
                        value={teamLeader}
                        onChange={(e) => handleLeaderChange(e.target.value)}
                        disabled={running}
                    />
                </div>
            </div>

            {/* Branch preview */}
            <div style={{
                marginTop: '0.75rem',
                padding: '0.5rem 0.875rem',
                background: 'rgba(0,212,255,0.06)',
                border: '1px solid rgba(0,212,255,0.2)',
                borderRadius: '6px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '8px',
            }}>
                <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)', letterSpacing: '0.06em', textTransform: 'uppercase', fontWeight: 600 }}>Branch</span>
                <code style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.78rem', color: 'var(--accent-cyan)' }}>
                    {branchPreview}
                </code>
            </div>

            <div className="input-actions">
                <button
                    id="run-agent-btn"
                    className="btn btn-primary"
                    onClick={handleRun}
                    disabled={running || !repoUrl.trim()}
                >
                    {running ? <><div className="spinner" /> Running…</> : <><span>⚡</span> Run Agent</>}
                </button>

                <div className="divider-label" style={{ flex: 'none', padding: '0 0.25rem' }}>or</div>

                <div className="demo-row">
                    <span className="demo-label">Quick demo:</span>
                    <button className="btn btn-demo-bug" onClick={fillBuggy} disabled={running} id="demo-buggy-btn">
                        🐛 Buggy Sample
                    </button>
                    <button className="btn btn-demo-clean" onClick={fillGithub} disabled={running} id="demo-github-btn">
                        🌐 GitHub Repo
                    </button>
                </div>
            </div>
        </section>
    );
}
