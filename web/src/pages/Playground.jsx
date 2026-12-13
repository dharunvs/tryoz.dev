import { useCallback, useEffect, useRef, useState } from 'react';
import Layout from '../components/Layout';
import DocMarkdown, { stripHeadingPath } from '../components/DocMarkdown';

const EXAMPLES = [
  'How do I run code after a response is sent?',
  'Declare a dependency with yield for a DB session',
  'Read a cookie from the request',
  'Return a custom status code',
  'Upload a file',
  'OAuth2 with password and bearer token',
];

const MODES = [
  ['hybrid', 'Hybrid'],
  ['dense', 'Dense only'],
  ['lexical', 'Full-text only'],
];

function resultTitle(result) {
  return result.heading_path?.at(-1) || result.document_path.split('/').at(-1) || 'Untitled section';
}

function CopyButton({ text, label = 'Copy' }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };
  return (
    <button type="button" className="pg-link" onClick={copy}>
      {copied ? 'Copied' : label}
    </button>
  );
}

function ResultCard({ result, rank }) {
  const [expanded, setExpanded] = useState(false);
  const body = stripHeadingPath(result.content, result.heading_path);
  const long = body.length > 900;

  return (
    <article className="pg-result">
      <div className="pg-result-top">
        <span className="pg-rank">{String(rank).padStart(2, '0')}</span>
        <h3>{resultTitle(result).replace(/`/g, '')}</h3>
        <span className="pg-score" title="Relevance score">{Number(result.score).toFixed(3)}</span>
      </div>
      <p className="pg-path">{(result.heading_path || []).join(' › ').replace(/`/g, '') || result.document_path}</p>
      <div className={`pg-body ${long && !expanded ? 'pg-body-clipped' : ''}`}>
        <DocMarkdown content={body} sourceUrl={result.source_url} />
      </div>
      <div className="pg-result-meta">
        <span className="pg-file">{result.document_path}</span>
        <span className="pg-actions">
          {long && (
            <button type="button" className="pg-link" onClick={() => setExpanded((v) => !v)}>
              {expanded ? 'Show less' : 'Show more'}
            </button>
          )}
          {result.source_url && (
            <a className="pg-link" href={result.source_url} target="_blank" rel="noopener noreferrer">
              View source
            </a>
          )}
          <CopyButton text={result.content} />
        </span>
      </div>
    </article>
  );
}

export default function PlaygroundPage() {
  const [catalog, setCatalog] = useState([]);
  const [library, setLibrary] = useState('');
  const [version, setVersion] = useState('');
  const [mode, setMode] = useState('hybrid');
  const [rerank, setRerank] = useState(true);
  const [query, setQuery] = useState('');
  const [state, setState] = useState({ status: 'loading', results: [], error: '' });
  const [summary, setSummary] = useState(null);
  const initialised = useRef(false);
  const mcpUrl = `${window.location.origin}/mcp/`;

  const search = useCallback(async (overrides = {}) => {
    const q = (overrides.query ?? query).trim();
    const lib = overrides.library ?? library;
    const ver = overrides.version ?? version;
    const m = overrides.mode ?? mode;
    const rr = overrides.rerank ?? rerank;
    if (!q) {
      setState({ status: 'error', results: [], error: 'Type a question first.' });
      return;
    }
    setState((s) => ({ ...s, status: 'searching', error: '' }));
    const started = performance.now();
    try {
      const params = new URLSearchParams({ query: q, limit: '8', mode: m, rerank: String(rr) });
      if (lib) params.set('library', lib);
      if (ver) params.set('version', ver);
      window.history.replaceState(null, '', `/playground?${new URLSearchParams({ library: lib, version: ver, q })}`);
      const response = await fetch(`/search?${params}`);
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(detail.detail || 'Search is temporarily unavailable.');
      }
      const data = await response.json();
      setSummary({
        count: data.results.length,
        library: data.library || 'all',
        version: data.version,
        mode: data.mode,
        reranked: data.reranked,
        ms: Math.round(performance.now() - started),
      });
      setState({ status: 'done', results: data.results, error: '' });
    } catch (error) {
      setSummary(null);
      setState({ status: 'error', results: [], error: error.message || 'Search could not be completed.' });
    }
  }, [query, library, version, mode, rerank]);

  useEffect(() => {
    if (initialised.current) return;
    initialised.current = true;
    (async () => {
      try {
        const response = await fetch('/libraries');
        if (!response.ok) throw new Error();
        const data = await response.json();
        setCatalog(data);
        if (!data.length) {
          setState({ status: 'empty-catalog', results: [], error: '' });
          return;
        }
        const params = new URLSearchParams(window.location.search);
        const lib = data.find((l) => l.library === params.get('library')) || data[0];
        const ver = lib.versions.find((v) => v.version === params.get('version')) || lib.versions[0];
        setLibrary(lib.library);
        setVersion(ver?.version || '');
        const q = params.get('q') || '';
        setQuery(q);
        if (q) search({ query: q, library: lib.library, version: ver?.version || '' });
        else setState({ status: 'idle', results: [], error: '' });
      } catch {
        setState({ status: 'error', results: [], error: 'Could not load the indexed libraries.' });
      }
    })();
  }, [search]);

  const versions = catalog.find((l) => l.library === library)?.versions || [];
  const busy = state.status === 'searching';

  const changeAndRerun = (patch) => {
    if (query.trim()) search(patch);
  };

  return (
    <Layout cta={false}>
      <div className="pg-page">
        <section className="site-shell pg-shell">
          <header className="pg-header">
            <p className="eyebrow">PLAYGROUND</p>
            <h1>Search the docs your agent sees</h1>
            <p>
              Ask a question about a library at a pinned version. These are the same passages Oz returns to your coding
              agent over MCP, each with a link to its source.
            </p>
          </header>

          <form
            className="pg-search"
            onSubmit={(event) => {
              event.preventDefault();
              search();
            }}
          >
            <div className="pg-query-row">
              <input
                className="pg-query"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="How do I run code after a response is sent?"
                aria-label="Question"
              />
              <button className="button button-light pg-submit" type="submit" disabled={busy}>
                {busy ? 'Searching…' : 'Search'}
              </button>
            </div>
            <div className="pg-controls">
              <label>
                <span>Library</span>
                <select
                  value={library}
                  onChange={(event) => {
                    const lib = catalog.find((l) => l.library === event.target.value);
                    const ver = lib?.versions[0]?.version || '';
                    setLibrary(event.target.value);
                    setVersion(ver);
                    changeAndRerun({ library: event.target.value, version: ver });
                  }}
                >
                  {catalog.map((l) => <option key={l.library} value={l.library}>{l.library}</option>)}
                </select>
              </label>
              <label>
                <span>Version</span>
                <select
                  value={version}
                  onChange={(event) => {
                    setVersion(event.target.value);
                    changeAndRerun({ version: event.target.value });
                  }}
                >
                  {versions.map((v, i) => (
                    <option key={v.version} value={v.version}>
                      {v.version}{i === 0 ? ' (latest)' : ''} · {v.chunk_count} chunks
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Mode</span>
                <select
                  value={mode}
                  onChange={(event) => {
                    setMode(event.target.value);
                    changeAndRerun({ mode: event.target.value });
                  }}
                >
                  {MODES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </select>
              </label>
              <label className="pg-toggle">
                <input
                  type="checkbox"
                  checked={rerank}
                  onChange={(event) => {
                    setRerank(event.target.checked);
                    changeAndRerun({ rerank: event.target.checked });
                  }}
                />
                <span>Rerank</span>
              </label>
            </div>
            <div className="pg-examples">
              <span>Try</span>
              {EXAMPLES.map((example) => (
                <button
                  key={example}
                  type="button"
                  className="pg-chip"
                  onClick={() => {
                    setQuery(example);
                    search({ query: example });
                  }}
                >
                  {example}
                </button>
              ))}
            </div>
          </form>

          <div className="pg-layout">
            <div className="pg-results" aria-live="polite">
              {summary && (
                <p className="pg-summary">
                  {summary.count} passages from <b>{summary.library}{summary.version ? ` ${summary.version}` : ''}</b> in{' '}
                  {summary.ms} ms <span className="pg-badge">{summary.mode}</span>
                  {summary.reranked && <span className="pg-badge">reranked</span>}
                </p>
              )}
              {state.status === 'error' && <p className="pg-notice">{state.error}</p>}
              {state.status === 'empty-catalog' && <p className="pg-empty">Nothing is indexed yet.</p>}
              {state.status === 'idle' && (
                <p className="pg-empty">Pick an example above or type your own question.</p>
              )}
              {state.status === 'done' && !state.results.length && (
                <p className="pg-empty">No passages matched. Try rephrasing.</p>
              )}
              {state.results.map((result, index) => (
                <ResultCard key={result.id} result={result} rank={index + 1} />
              ))}
            </div>

            <aside className="pg-mcp">
              <p className="eyebrow">USE IT FROM YOUR AGENT</p>
              <h2>Connect over MCP</h2>
              <p>
                Two tools: <code>list_libraries</code> and <code>search_docs</code>. No API key.
              </p>
              <span className="pg-mcp-label">Claude Code</span>
              <pre>{`claude mcp add --transport http oz ${mcpUrl}`}</pre>
              <CopyButton text={`claude mcp add --transport http oz ${mcpUrl}`} label="Copy command" />
              <span className="pg-mcp-label">Cursor, VS Code, Windsurf (mcp.json)</span>
              <pre>{JSON.stringify({ mcpServers: { oz: { url: mcpUrl } } }, null, 2)}</pre>
              <a className="pg-link" href="/docs/mcp">Full setup guide →</a>
            </aside>
          </div>
        </section>
      </div>
    </Layout>
  );
}
