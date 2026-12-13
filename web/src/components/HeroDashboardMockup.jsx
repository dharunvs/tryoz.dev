import { useEffect, useState } from 'react';
import { librariesData } from '../data/libraries';

function ago(iso) {
  if (!iso) return '—';
  const minutes = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (minutes < 60) return minutes <= 1 ? 'Just now' : `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} h ago`;
  return `${Math.round(hours / 24)} days ago`;
}

function iconFor(library) {
  return librariesData.find((item) => item.name.toLowerCase() === library.toLowerCase())?.svg;
}

// Rows come from this server's /libraries endpoint: what is really indexed.
function useIndexedVersions() {
  const [rows, setRows] = useState(null);
  useEffect(() => {
    let cancelled = false;
    fetch('/libraries')
      .then((response) => (response.ok ? response.json() : []))
      .then((libraries) => {
        if (cancelled) return;
        setRows(
          libraries.flatMap((library) =>
            library.versions.map((version, index) => ({
              key: version.source_id,
              library: library.library,
              version: version.version,
              latest: index === 0,
              chunks: version.chunk_count,
              commit: (version.commit || '').slice(0, 7),
              syncedAt: version.synced_at,
            })),
          ),
        );
      })
      .catch(() => !cancelled && setRows([]));
    return () => {
      cancelled = true;
    };
  }, []);
  return rows;
}

export function HeroDashboardMockup() {
  const rows = useIndexedVersions();
  return (
    <div className="hero-dashboard-ui">
      {/* Sidebar */}
      <aside className="dashboard-sidebar">
        <div className="sidebar-header">
          <div className="workspace-icon">
            <img src="/images/Asset%204.png" alt="" aria-hidden="true" />
          </div>
          <span className="workspace-name">Oz</span>
        </div>
        
        <nav className="sidebar-nav">
          <div className="nav-group">
            <span className="nav-group-title">INDEX</span>
            <span className="nav-item active">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
              Libraries
            </span>
            <a href="/playground" className="nav-item">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
              Search
            </a>
            <a href="/docs/mcp" className="nav-item">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>
              MCP setup
            </a>
            <a href="/docs" className="nav-item">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline></svg>
              Docs
            </a>
          </div>
        </nav>
      </aside>

      {/* Main Content */}
      <main className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <h2>Indexed versions</h2>
            <p>Live from this server's index. Each version is its own snapshot.</p>
          </div>
          <div className="dashboard-search">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
            <input type="text" placeholder="Search the docs…" onFocus={() => { window.location.href = '/playground'; }} />
          </div>
        </header>

        <div className="dashboard-content-area">
          <div className="libraries-list-container">
            <div className="libraries-list-header">
              <div className="col-name">Name</div>
              <div className="col-status">Status</div>
              <div className="col-pages">Chunks</div>
              <div className="col-last-sync">Last Sync</div>
            </div>
            
            <div className="libraries-list">
              {rows === null ? (
                <div className="library-row"><div className="col-name">Loading the index…</div></div>
              ) : rows.length === 0 ? (
                <div className="library-row"><div className="col-name">Nothing indexed yet.</div></div>
              ) : rows.map((row, i) => {
                const svg = iconFor(row.library);
                return (
                  <a key={row.key} href={`/playground?library=${encodeURIComponent(row.library)}&version=${encodeURIComponent(row.version)}`} className="library-row" style={{ animationDelay: `${i * 0.05}s`, color: 'inherit', textDecoration: 'none' }}>
                    <div className="col-name library-name-cell">
                      {svg ? (
                        <div className="lib-icon-wrapper" dangerouslySetInnerHTML={{ __html: svg.replace('<svg ', '<svg fill="currentColor" ') }} />
                      ) : (
                        <div className="lib-icon-placeholder" />
                      )}
                      <span className="lib-name">{row.library} {row.version}{row.latest ? ' · latest' : ''}</span>
                    </div>
                    <div className="col-status">
                      <span className="status-badge synced">
                        <span className="status-dot"></span> {row.commit || 'Synced'}
                      </span>
                    </div>
                    <div className="col-pages">{row.chunks.toLocaleString()} chunks</div>
                    <div className="col-last-sync">{ago(row.syncedAt)}</div>
                  </a>
                );
              })}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
