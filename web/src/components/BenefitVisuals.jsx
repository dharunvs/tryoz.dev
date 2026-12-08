import React from 'react';

export function DeveloperFriendlyVisual() {
  return (
    <div className="bv-card bv-components">
      <div className="bv-header">
        <h4>Efficient Context</h4>
        <span className="bv-subtitle">Right docs only</span>
      </div>
      <div className="bv-grid">
        <div className="bv-block">
          <div className="bv-icon" style={{color: '#19756e'}}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          </div>
          <h5>Targeted docs</h5>
          <p>Less context noise</p>
        </div>
        <div className="bv-block">
          <div className="bv-icon" style={{color: '#19756e'}}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>
          </div>
          <h5>Fewer retries</h5>
          <p>Better first answers</p>
        </div>
        <div className="bv-block">
          <div className="bv-icon" style={{color: '#19756e'}}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
          </div>
          <h5>Smaller prompts</h5>
          <p>Lower token usage</p>
        </div>
        <div className="bv-block">
          <div className="bv-icon" style={{color: '#19756e'}}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M2 12h4l3-9 5 18 3-9h5"/></svg>
          </div>
          <h5>MCP ready</h5>
          <p>Direct agent access</p>
        </div>
      </div>
    </div>
  );
}

export function DocsIndexedVisual() {
  return (
    <div className="bv-card bv-trace">
      <div className="bv-header bv-flex">
        <h4>Grounded Answers</h4>
        <div className="bv-badge" style={{color: '#19756e', background: 'rgba(25, 117, 110, 0.1)'}}>
          <span className="bv-dot" style={{background: '#19756e'}}></span> Docs verified
        </div>
      </div>
      <div className="bv-list">
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <span className="bv-label">Vector search, top 50</span>
          <span className="bv-time">24ms</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <span className="bv-label">Full-text search, top 50</span>
          <span className="bv-time">11ms</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <span className="bv-label">Fuse with RRF</span>
          <span className="bv-time">42ms</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <span className="bv-label">Rerank, cite commit</span>
          <span className="bv-time">0.8s</span>
        </div>
      </div>
    </div>
  );
}

export function AlwaysUpdatedVisual() {
  return (
    <div className="bv-card bv-trace">
      <div className="bv-header bv-flex">
        <h4>Version Sync</h4>
        <span className="bv-subtitle">Auto-updating</span>
      </div>
      <div className="bv-list">
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', paddingRight: '12px', alignItems: 'center'}}>
            <span className="bv-label" style={{margin: 0}}>FastAPI</span>
            <span style={{color: 'var(--muted)', fontSize: '12px', fontFamily: 'var(--mono)'}}>0.165.2</span>
          </div>
          <span className="bv-time">Synced</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', paddingRight: '12px', alignItems: 'center'}}>
            <span className="bv-label" style={{margin: 0}}>FastAPI</span>
            <span style={{color: 'var(--muted)', fontSize: '12px', fontFamily: 'var(--mono)'}}>0.115.0</span>
          </div>
          <span className="bv-time">Synced</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', paddingRight: '12px', alignItems: 'center'}}>
            <span className="bv-label" style={{margin: 0}}>FastAPI</span>
            <span style={{color: 'var(--muted)', fontSize: '12px', fontFamily: 'var(--mono)'}}>0.95.0</span>
          </div>
          <span className="bv-time">Synced</span>
        </div>
        <div className="bv-item">
          <div className="bv-check">✓</div>
          <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', paddingRight: '12px', alignItems: 'center'}}>
            <span className="bv-label" style={{margin: 0}}>Your library</span>
            <span style={{color: 'var(--muted)', fontSize: '12px', fontFamily: 'var(--mono)'}}>any tag</span>
          </div>
          <span className="bv-time">Synced</span>
        </div>
      </div>
    </div>
  );
}
