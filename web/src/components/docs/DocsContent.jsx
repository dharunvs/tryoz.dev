import { useState } from 'react';
import { TRYOZ_GITHUB_URL, TRYOZ_MCP_URL, buildMCPClients } from '../../data/docs';

function copyText(value) {
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    return navigator.clipboard.writeText(value);
  }

  const textarea = document.createElement('textarea');
  textarea.value = value;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.top = '-1000px';
  textarea.style.left = '-1000px';
  document.body.appendChild(textarea);
  textarea.focus();
  textarea.select();
  document.execCommand('copy');
  document.body.removeChild(textarea);
  return Promise.resolve();
}

export function CodeBlock({ children }) {
  const [copied, setCopied] = useState(false);
  const code = String(children);

  async function handleCopy() {
    await copyText(code);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1400);
  }

  return (
    <div className="docs-code-block">
      <button type="button" onClick={handleCopy}>
        {copied ? 'Copied' : 'Copy'}
      </button>
      <pre>
        <code>{code}</code>
      </pre>
    </div>
  );
}

function Callout({ children }) {
  return <aside className="docs-callout">{children}</aside>;
}


function Section({ kicker, title, lede, children }) {
  return (
    <section className="docs-section">
      <p className="docs-kicker">{kicker}</p>
      <h1>{title}</h1>
      <p className="docs-lede">{lede}</p>
      {children}
    </section>
  );
}

function Definitions({ items, compact = false }) {
  return (
    <dl className={`docs-def-list ${compact ? 'compact' : ''}`}>
      {items.map(([term, description]) => (
        <div key={term}>
          <dt>{term}</dt>
          <dd>{description}</dd>
        </div>
      ))}
    </dl>
  );
}

function Overview() {
  return (
    <Section
      kicker="Get Started"
      title="Introduction"
      lede="Oz serves library documentation pinned to exact versions, so coding agents write code against the API you actually use instead of the one they remember from training."
    >
      <p>
        Docs are indexed per version from the library's Git repository, retrieved with hybrid search and a
        cross-encoder reranker, and served to agents over MCP. Everything — engine, MCP server, evaluation and this
        site — is one open-source repository on{' '}
        <a href={TRYOZ_GITHUB_URL} target="_blank" rel="noreferrer">GitHub</a>.
      </p>
      <div className="docs-summary-grid">
        <article>
          <h2>Pin</h2>
          <p>Each library version is its own snapshot, tied to a tag and commit.</p>
        </article>
        <article>
          <h2>Retrieve</h2>
          <p>Vector and full-text search, fused with RRF, then reranked by a cross-encoder.</p>
        </article>
        <article>
          <h2>Serve</h2>
          <p>Agents call <code>search_docs</code> over MCP and get passages with commit-pinned links.</p>
        </article>
      </div>

      <h2 id="core-concepts">Core concepts</h2>
      <Definitions
        items={[
          ['Library', <>A documentation project such as <code>fastapi</code>.</>],
          ['Version', <>A tag such as <code>0.115.0</code>. Each version is indexed separately; the newest is the default.</>],
          ['Source', <>One indexed snapshot, identified as <code>library@version</code>, e.g. <code>fastapi@0.115.0</code>.</>],
          ['Passage', 'A heading-aware chunk of a doc page, returned with its file path and GitHub link.'],
        ]}
      />

      <h2 id="agent-rules">Agent rules</h2>
      <ul className="docs-list">
        <li>Look up third-party APIs with Oz before relying on memory.</li>
        <li>Pass the version from the project's lockfile or requirements; leave it out only when none is pinned.</li>
        <li>Ask narrow questions; one concept per query retrieves better than a paragraph.</li>
        <li>Answer from the returned passages and cite the source link.</li>
      </ul>
    </Section>
  );
}

function Quickstart() {
  return (
    <Section
      kicker="Get Started"
      title="Quickstart"
      lede="Connect an MCP-capable coding agent to the public Oz server in one step. No account or key is needed."
    >
      <h2 id="connect-agent">Connect an agent</h2>
      <p>For Claude Code:</p>
      <CodeBlock>{`claude mcp add --transport http oz ${TRYOZ_MCP_URL}`}</CodeBlock>
      <p>
        Other clients are listed on the <a href="/docs/mcp">MCP</a> page. You can also try queries in the browser on
        the <a href="/playground">search page</a>.
      </p>

      <h2 id="ask-question">Ask a question</h2>
      <p>Mention the library and version; the agent will call <code>search_docs</code>.</p>
      <CodeBlock>Using fastapi 0.95.0 docs, how do I declare a dependency with yield?</CodeBlock>
      <Callout>
        The public server indexes FastAPI 0.95.0, 0.115.0 and 0.165.2. Ask your agent to call{' '}
        <code>list_libraries</code> to see what is available.
      </Callout>

      <h2 id="self-host">Run your own</h2>
      <p>The full stack — app, Postgres with pgvector, and local models — runs with Docker Compose:</p>
      <CodeBlock>{`git clone ${TRYOZ_GITHUB_URL}
cd tryoz.dev
docker compose -f docker-compose.prod.yml up -d --build`}</CodeBlock>
      <p>Then index a version as shown on the <a href="/docs/ingest">Ingest</a> page.</p>
    </Section>
  );
}

function Mcp() {
  return (
    <Section
      kicker="Use Oz"
      title="MCP"
      lede="MCP is the main way agents use Oz. The server exposes two tools over streamable HTTP, and the same tools over stdio for local use."
    >
      <Definitions
        compact
        items={[
          ['Endpoint', <code>{TRYOZ_MCP_URL}</code>],
          ['Transport', <><code>streamable_http</code> (stateless) or <code>stdio</code></>],
          ['Auth', 'None on the public read-only server.'],
        ]}
      />

      <h2 id="tools">Tools</h2>
      <Definitions
        items={[
          ['list_libraries()', 'Every indexed library with its versions (newest first) and chunk counts.'],
          [
            'search_docs(query, library, version?, limit?)',
            'Top passages for the question from that exact version, reranked, each with a heading path and a commit-pinned source link. limit defaults to 5, maximum 10.',
          ],
        ]}
      />

      <h2 id="client-configurations">Client configurations</h2>
      <div className="docs-client-list">
        {buildMCPClients(TRYOZ_MCP_URL).map((client) => (
          <article className="docs-client-card" key={client.name}>
            <h3>{client.name}</h3>
            <p className="docs-client-path">
              Config: <code>{client.configPath}</code>
            </p>
            <CodeBlock>{client.setup}</CodeBlock>
          </article>
        ))}
      </div>

      <h2 id="stdio">Local stdio</h2>
      <p>Run the server as a subprocess of your agent. It reads the same database as the web app.</p>
      <CodeBlock>{`{
  "mcpServers": {
    "oz": { "command": "python", "args": ["-m", "app.mcp.server"], "cwd": "/path/to/tryoz" }
  }
}`}</CodeBlock>
    </Section>
  );
}

function Api() {
  return (
    <Section
      kicker="Use Oz"
      title="REST API"
      lede="The same retrieval is available over plain HTTP. An interactive OpenAPI reference is served at /api/docs."
    >
      <h2 id="libraries">GET /libraries</h2>
      <CodeBlock>{`curl https://tryoz.dev/libraries`}</CodeBlock>
      <p>Returns each library with its versions, commits, chunk counts and sync times.</p>

      <h2 id="search">GET /search</h2>
      <CodeBlock>{`curl -G https://tryoz.dev/search \\
  --data-urlencode 'query=background tasks' \\
  -d library=fastapi -d version=0.95.0 -d limit=5`}</CodeBlock>
      <Definitions
        items={[
          ['query', 'The question (required, up to 2,000 characters).'],
          ['library', <>Library name, e.g. <code>fastapi</code>.</>],
          ['version', <>Tag (<code>0.115.0</code> or <code>v0.115.0</code>) or a commit prefix of 7+ characters. Defaults to the newest.</>],
          ['mode', <><code>hybrid</code> (default), <code>dense</code> or <code>lexical</code>.</>],
          ['rerank', <><code>true</code> (default) or <code>false</code> to skip the cross-encoder.</>],
          ['limit', 'Number of passages, 1–20.'],
        ]}
      />

      <h2 id="errors">Errors</h2>
      <Definitions
        items={[
          ['404', 'Unknown library or version. The message lists the versions that are available.'],
          ['422', 'Invalid parameters.'],
          ['503', 'The embedding model or reranker is unavailable.'],
        ]}
      />
    </Section>
  );
}

function Retrieval() {
  return (
    <Section
      kicker="How it works"
      title="Retrieval"
      lede="Oz combines semantic and keyword search, then lets a cross-encoder make the final call."
    >
      <h2 id="pipeline">Pipeline</h2>
      <ol className="docs-list">
        <li>Resolve the library and version to one indexed snapshot.</li>
        <li>Embed the query with <code>BAAI/bge-small-en-v1.5</code> and take the 50 nearest chunks from pgvector.</li>
        <li>Take the 50 best Postgres full-text matches (English stemming, any-term match ranked by coverage).</li>
        <li>Merge both lists with reciprocal-rank fusion (k = 60).</li>
        <li>Rescore the top 20 with the <code>ms-marco-MiniLM-L-6-v2</code> cross-encoder and return the best.</li>
      </ol>
      <p>Both models run locally on ONNX; no external API is called at query time.</p>

      <h2 id="versions">Version resolution</h2>
      <p>
        Without a version, the newest indexed release is used. Scoping matters: with three FastAPI versions indexed, an
        unscoped search returns passages from the wrong version 64% of the time; scoped search returns none.
      </p>

      <h2 id="good-queries">Good queries</h2>
      <ul className="docs-list">
        <li><code>run code after the response is sent</code> rather than <code>BackgroundTasks</code> alone.</li>
        <li><code>dependency with yield for a database session</code> rather than a whole error log.</li>
        <li>One concept per query; issue a second query for a second concept.</li>
      </ul>
    </Section>
  );
}

function Ingest() {
  return (
    <Section
      kicker="How it works"
      title="Ingest"
      lede="A version is indexed from the library's Git repository at a pinned tag and commit."
    >
      <h2 id="run-flow">Run flow</h2>
      <ol className="docs-list">
        <li>Partial clone at the tag (blobs over 1 MB are never downloaded).</li>
        <li>Verify the checked-out commit matches the pin.</li>
        <li>Parse Markdown and MDX into heading-aware prose and code chunks.</li>
        <li>Embed chunks in batches and swap the snapshot in one transaction.</li>
      </ol>

      <h2 id="safeguards">Safeguards</h2>
      <ul className="docs-list">
        <li>Preflight reports record the commit, selected blob IDs and a manifest digest before any content is read.</li>
        <li>Oversized repositories need explicit approval.</li>
        <li>A sync manifest removes deleted or renamed pages, so no stale chunks remain.</li>
        <li>Public deployments run read-only: visitors can search but cannot start ingestion.</li>
      </ul>

      <h2 id="add-a-version">Add a version</h2>
      <CodeBlock>{`python -m scripts.ingest_source https://github.com/fastapi/fastapi \\
  --name fastapi --id fastapi@0.115.0 --branch 0.115.0 \\
  --expected-commit 40e33e492dbf4af6172997f4e3238a32e56cbe26 \\
  --include-glob 'docs/en/docs/**/*.md'`}</CodeBlock>
      <p>About four minutes per FastAPI version on eight CPU cores.</p>
    </Section>
  );
}

function Evaluation() {
  return (
    <Section
      kicker="How it works"
      title="Evaluation"
      lede="Retrieval changes are judged against a fixed question set, not by eye."
    >
      <h2 id="dataset">Dataset</h2>
      <p>
        40 real developer questions about FastAPI 0.115.0, each labelled with the doc page (and, where useful, the
        heading) that answers it. The corpus is pinned to commit <code>40e33e4</code>.
      </p>

      <h2 id="results">Results</h2>
      <Definitions
        items={[
          ['Full-text only', 'Recall@5 75%, MRR 0.58, 11 ms'],
          ['Vector only', 'Recall@5 90%, MRR 0.79, 24 ms'],
          ['Hybrid (RRF)', 'Recall@5 88%, MRR 0.78, 42 ms'],
          ['Hybrid + rerank', 'Recall@1 75%, Recall@5 92%, MRR 0.83, 803 ms'],
          ['Version leakage', '64% wrong-version passages unscoped, 0% scoped'],
        ]}
      />
      <p>Latency is the median on CPU. Reranking is the step that lifts quality; fusion alone did not beat vector search on this corpus.</p>

      <h2 id="reproduce">Reproduce</h2>
      <CodeBlock>python -m eval.evaluate --compare</CodeBlock>
      <p>Writes <code>eval/RESULTS.md</code> and <code>eval/reports/comparison.json</code>.</p>
    </Section>
  );
}

const pages = {
  overview: Overview,
  quickstart: Quickstart,
  mcp: Mcp,
  api: Api,
  retrieval: Retrieval,
  ingest: Ingest,
  evaluation: Evaluation,
};

export default function DocsContent({ sectionId }) {
  const Page = pages[sectionId] ?? Overview;
  return <Page />;
}
