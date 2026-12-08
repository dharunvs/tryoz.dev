import { SectionHeading } from './Layout';

// Numbers come from `python -m eval.evaluate --compare` (eval/RESULTS.md):
// 40 labelled questions over FastAPI 0.115.0 docs, CPU-only inference.
const configurations = [
  { name: 'Full-text only', detail: 'Postgres tsvector', recall1: 48, recall5: 75, mrr: 0.58, latency: '11 ms' },
  { name: 'Vector only', detail: 'pgvector, bge-small', recall1: 72, recall5: 90, mrr: 0.79, latency: '24 ms' },
  { name: 'Hybrid', detail: 'RRF fusion', recall1: 70, recall5: 88, mrr: 0.775, latency: '42 ms' },
  { name: 'Hybrid + rerank', detail: 'MiniLM cross-encoder', recall1: 75, recall5: 92, mrr: 0.829, latency: '803 ms', best: true },
];

const pipeline = [
  ['Pin', 'Docs are cloned at an exact tag and commit; every citation links to that commit.'],
  ['Chunk', 'Markdown is split along headings into prose and code chunks.'],
  ['Retrieve', 'Top 50 by vector similarity and top 50 by full-text rank, merged with reciprocal-rank fusion.'],
  ['Rerank', 'A cross-encoder rescores the top 20 candidates against the question.'],
  ['Serve', 'The same results go out over MCP, REST and the search page.'],
];

function Bar({ value, best }) {
  return (
    <div className="bench-bar" aria-hidden="true">
      <span style={{ width: `${value}%` }} className={best ? 'is-best' : ''} />
    </div>
  );
}

export function BenchmarksSection() {
  return (
    <section className="bench-section" id="benchmarks">
      <div className="site-shell">
        <SectionHeading
          eyebrow="BENCHMARKS"
          title="Measured, not promised"
          text="40 real FastAPI questions, each labelled with the page that answers it. Every retrieval change is scored against this set."
        />

        <div className="bench-grid">
          <div className="bench-card">
            <h3>Finding the right page</h3>
            <table className="bench-table">
              <thead>
                <tr>
                  <th>Retrieval</th>
                  <th>Recall@1</th>
                  <th>Recall@5</th>
                  <th>MRR</th>
                  <th>p50</th>
                </tr>
              </thead>
              <tbody>
                {configurations.map((row) => (
                  <tr key={row.name} className={row.best ? 'is-best' : ''}>
                    <td>
                      <strong>{row.name}</strong>
                      <small>{row.detail}</small>
                    </td>
                    <td>{row.recall1}%</td>
                    <td>
                      {row.recall5}%
                      <Bar value={row.recall5} best={row.best} />
                    </td>
                    <td>{row.mrr.toFixed(2)}</td>
                    <td>{row.latency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="bench-card bench-leak">
            <h3>Version mix-ups</h3>
            <p>Share of top-5 passages from the wrong FastAPI version, with 0.95, 0.115 and 0.165 all indexed.</p>
            <div className="leak-row">
              <span>Unscoped search</span>
              <strong className="leak-bad">64%</strong>
            </div>
            <Bar value={64} />
            <div className="leak-row">
              <span>Oz, scoped to your version</span>
              <strong className="leak-good">0%</strong>
            </div>
            <Bar value={0} best />
          </div>
        </div>

        <ol className="bench-pipeline">
          {pipeline.map(([title, text], index) => (
            <li key={title}>
              <span>{String(index + 1).padStart(2, '0')}</span>
              <h4>{title}</h4>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

export function StatsStrip() {
  const stats = [
    ['93%', 'right page in top 5'],
    ['0.83', 'mean reciprocal rank'],
    ['0%', 'wrong-version passages'],
    ['MCP', 'Claude Code, Cursor, Codex'],
  ];
  return (
    <section className="logos-section">
      <div className="site-shell stats-strip">
        {stats.map(([value, label]) => (
          <div key={label}>
            <strong>{value}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
