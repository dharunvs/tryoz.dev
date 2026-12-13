import React from 'react';
import { mcpURL } from '../data/siteData';

export function IndexDocsVisual() {
  return (
    <div className="frosted-panel">
      <div className="frosted-header">
        <span className="frosted-title">Index Docs</span>
        <span className="frosted-status"><span className="status-dot green"></span> Syncing</span>
      </div>

      <div className="frosted-stats-row">
        <div className="frosted-stat-box">
          <span className="stat-value">404</span>
          <span className="stat-label">Doc pages indexed</span>
        </div>
        <div className="frosted-stat-box">
          <span className="stat-value">8,504</span>
          <span className="stat-label">Chunks embedded</span>
        </div>
      </div>

      <div className="frosted-list">
        <div className="frosted-list-item">
          <div className="frosted-check">✓</div>
          <span className="frosted-list-text">GitHub Repo</span>
          <span className="frosted-badge">Connected</span>
        </div>
        <div className="frosted-list-item">
          <div className="frosted-check">✓</div>
          <span className="frosted-list-text">Pinned commit</span>
          <span className="frosted-badge">Verified</span>
        </div>
        <div className="frosted-list-item">
          <div className="frosted-check">✓</div>
          <span className="frosted-list-text">Markdown + MDX</span>
          <span className="frosted-badge">Parsed</span>
        </div>
      </div>
    </div>
  );
}

export function LiveIndexingVisual() {
  return (
    <div className="frosted-panel">
      <div className="frosted-header">
        <span className="frosted-title">Live Indexing</span>
        <span className="frosted-status"><span className="status-dot green"></span> Active</span>
      </div>

      <div className="frosted-stats-row">
        <div className="frosted-stat-box">
          <span className="stat-value">~4 min</span>
          <span className="stat-label">Per version, 8 CPUs</span>
        </div>
        <div className="frosted-stat-box">
          <span className="stat-value">Atomic</span>
          <span className="stat-label">Snapshot swap</span>
        </div>
      </div>

      <div className="frosted-logs">
        <div className="frosted-log-item">
          <span className="log-time">14:02:11</span>
          <span className="log-msg">Fetching fastapi@0.115.0</span>
        </div>
        <div className="frosted-log-item">
          <span className="log-time">14:02:14</span>
          <span className="log-msg">Parsing 143 docs</span>
        </div>
        <div className="frosted-log-item">
          <span className="log-time">14:02:18</span>
          <span className="log-msg highlight">Embedding 3,135 chunks</span>
        </div>
      </div>
    </div>
  );
}

export function AskDocsVisual() {
  return (
    <div className="frosted-panel">
      <div className="frosted-header">
        <span className="frosted-title">Ask Docs</span>
        <span className="frosted-status"><span className="status-dot green"></span> Ready</span>
      </div>

      <div className="frosted-chat-wrapper">
        <div className="frosted-chat-bubble user">
          How do I run code after the response is sent?
        </div>
        <div className="frosted-chat-bubble system">
          <div className="system-tag">Oz Context</div>
          From <strong>fastapi 0.115.0</strong> docs, tutorial/background-tasks.md:
          <div className="frosted-code-block">
            <code>def send(email: str, tasks: BackgroundTasks):<br/>&nbsp;&nbsp;tasks.add_task(write_notification, email)</code>
          </div>
        </div>
      </div>

      <div className="frosted-stats-row" style={{ marginTop: '16px' }}>
        <div className="frosted-stat-box">
          <span className="stat-value">0.8s</span>
          <span className="stat-label">Search + rerank</span>
        </div>
        <div className="frosted-stat-box">
          <span className="stat-value">5</span>
          <span className="stat-label">Passages, reranked</span>
        </div>
      </div>
    </div>
  );
}

export function McpEndpointVisual() {
  return (
    <div className="frosted-panel">
      <div className="frosted-header">
        <span className="frosted-title">MCP Connection</span>
        <span className="frosted-status"><span className="status-dot green"></span> Connected</span>
      </div>

      <div className="frosted-code-snippet">
        <div className="snippet-header">Terminal</div>
        <code>$ claude mcp add --transport http oz {mcpURL}</code>
      </div>

      <div className="frosted-list">
        <div className="frosted-list-item">
          <div className="frosted-check">✓</div>
          <span className="frosted-list-text">Claude Code</span>
          <span className="frosted-badge success">Active</span>
        </div>
        <div className="frosted-list-item">
          <div className="frosted-check">✓</div>
          <span className="frosted-list-text">Cursor IDE</span>
          <span className="frosted-badge success">Active</span>
        </div>
        <div className="frosted-list-item">
          <div className="frosted-check" style={{ color: '#F59E0B' }}>↻</div>
          <span className="frosted-list-text">Codex, VS Code, Windsurf</span>
          <span className="frosted-badge pending">Any MCP client</span>
        </div>
      </div>
    </div>
  );
}
