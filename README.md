# Oz (tryoz.dev): version-aware documentation search for coding agents

Coding agents often get library APIs wrong because they answer from whichever
version they saw in training. TryOZ indexes a library's docs at **pinned
versions** and serves the passages for the exact version you use, with a
commit-pinned citation for every passage. You can use it from a web page, a
REST API, or as an **MCP server** inside Claude Code, Cursor and other agents.

This one repository holds everything: the retrieval engine, the MCP server, the
evaluation, and the product site at [tryoz.dev](https://tryoz.dev).

```bash
claude mcp add --transport http oz https://tryoz.dev/mcp/
```

- **Hybrid retrieval**: pgvector cosine search plus Postgres full-text search, fused with reciprocal-rank fusion
- **Cross-encoder reranking** of the top 30 fused candidates
- **Version-aware**: each library version is its own snapshot (`fastapi@0.95.0`, `fastapi@0.115.0`, `fastapi@0.165.2`), with *latest* as the default
- **Runs locally**: embeddings (`bge-small-en-v1.5`) and the reranker (`ms-marco-MiniLM-L-6-v2`) run in-process on ONNX, so no API key is needed
- **Measured**: a 40-question eval set with Recall@k, MRR, latency and a cross-version leakage check

## Repository layout

| Path | What |
| --- | --- |
| `app/` | FastAPI app: retrieval, ingestion, MCP server, admin pages |
| `web/` | Product site (Vite + React) |
| `eval/` | Question set, evaluator, results |
| `migrations/` | Alembic schema migrations |
| `tests/` | Unit and end-to-end tests |

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        G[Git repo @ tag] -->|partial clone, preflight,\ncommit pin| P[Markdown parser\nheading-aware chunks]
        P --> E[bge-small embeddings]
        E --> DB[(Postgres\npgvector + tsvector)]
    end
    subgraph Query
        Q[query + library + version] --> R{resolve version}
        R --> D[dense top-50]
        R --> L[full-text top-50]
        D --> F[RRF fusion]
        L --> F
        F --> X[cross-encoder rerank top-30]
        X --> O[passages + pinned GitHub links]
    end
    DB --> D
    DB --> L
    O --> API[REST /search]
    O --> MCP[MCP search_docs]
    O --> UI[Web playground]
```

Every version is an atomic snapshot: a re-ingest replaces all of a source's
chunks in one transaction, and a sync manifest ensures that deleted or renamed
files cannot leave stale chunks behind.

## Results

Corpus: FastAPI docs at `0.115.0` (commit `40e33e4`, 3,135 chunks). There are 40
questions, each labelled with the doc page that answers it.

| Configuration | Recall@1 | Recall@5 | MRR | p50 latency |
|---|---:|---:|---:|---:|
| Dense (vector only) | 72% | 90% | 0.790 | 24 ms |
| Lexical (Postgres full-text only) | 48% | 75% | 0.580 | 11 ms |
| Hybrid (dense + full-text, RRF) | 70% | 88% | 0.775 | 42 ms |
| Hybrid + cross-encoder rerank | 75% | 92% | 0.829 | 803 ms |

Latency is measured on CPU (WSL, 8 cores). Reranking costs about 0.8 s and buys +5 points of
Recall@1. Fusion alone did not beat dense search on this corpus; the reranker is
what lifts it. That is why reranking is on by default and can be turned off per request.

**Why version scoping matters.** With three FastAPI versions indexed, an unscoped
search returns passages from the *wrong* version most of the time:

| Search | Wrong-version passages |
|---|---:|
| Unscoped (all versions mixed) | 64% |
| Scoped to the requested version | 0% |


Reproduce with `python -m eval.evaluate --compare` (writes `eval/RESULTS.md`).

## Use it from your agent (MCP)

Two tools are exposed: `list_libraries` and `search_docs(query, library, version?, limit?)`.

**Claude Code**

```bash
claude mcp add --transport http tryoz http://localhost:8000/mcp/
```

**Cursor / Windsurf / any MCP client** (`mcp.json`)

```json
{ "mcpServers": { "tryoz": { "url": "http://localhost:8000/mcp/" } } }
```

**stdio** (no server needed, reads the same database)

```json
{ "mcpServers": { "tryoz": { "command": "python", "args": ["-m", "app.mcp.server"], "cwd": "/path/to/tryoz" } } }
```

Then ask your agent something like *"Using fastapi 0.95.0 docs, how do I declare a
dependency with yield?"*

## Run it

**Docker (app + pgvector, models baked in)**

```bash
docker compose -f docker-compose.prod.yml up -d --build
# index a version (about 4 minutes per FastAPI version on 8 cores)
docker compose -f docker-compose.prod.yml exec app python -m scripts.ingest_source \
  https://github.com/fastapi/fastapi --name fastapi --id fastapi@0.115.0 \
  --branch 0.115.0 --expected-commit 40e33e492dbf4af6172997f4e3238a32e56cbe26 \
  --include-glob 'docs/en/docs/**/*.md'
open http://localhost:8000
```

`READ_ONLY=true` (the default in the prod compose file) lets visitors search and
use MCP but blocks them from adding or syncing sources. The compose file also runs
Caddy for HTTPS; [DEPLOY.md](DEPLOY.md) walks through putting it on a server.

**Local development**

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
docker compose up -d postgres
alembic upgrade head
cd web && npm install && npm run build && cd ..
uvicorn app.main:app --reload
```

| Page | Path |
| --- | --- |
| Product site (landing, docs, contact) | `/`, `/docs`, `/contact` |
| Search playground | `/playground` |
| Source admin (add, sync, inspect runs) | `/admin` |
| OpenAPI reference | `/api/docs` |
| MCP endpoint | `/mcp/` |

The site is a Vite + React app in [`web/`](web). FastAPI serves its build from
`web/dist`; the Docker image builds it automatically. To work on it with hot reload
(API calls are proxied to the backend on :8000):

```bash
cd web && npm install && npm run dev   # http://localhost:3000
```

### REST API

```bash
curl -G localhost:8000/libraries
curl -G localhost:8000/search --data-urlencode 'query=background tasks' \
  -d library=fastapi -d version=0.95.0 -d mode=hybrid -d rerank=true
```

`mode` is one of `hybrid`, `dense` or `lexical`. `version` accepts a tag (`0.115.0`
or `v0.115.0`) or a commit prefix of at least 7 characters. Leave it out to get the newest
indexed version. If you ask for an unknown version, the 404 lists the versions that
are available.

## Ingestion safeguards

Repository selection is reviewable and pinned. `POST /sources/preflights`
returns a persisted report covering the resolved commit, the selected blob IDs,
size limits and a SHA-256 manifest digest. A sync verifies those exact blobs at
that exact commit before reading any content, so citations always point to a
commit rather than a moving branch. Oversized repositories need explicit
approval. Fetches use a partial clone (`blob:limit=1m`), so large binaries are
never downloaded.

## Tests

```bash
pytest            # 80 tests; the e2e suite starts its own pgvector container on :55433
```

The end-to-end test runs migrations against a fresh pgvector database, ingests a
tiny local Git repository and queries the real `/search` endpoint. GitHub
Actions runs the same suite on every change.

## Configuration

See [`.env.example`](.env.example). The key settings are `EMBEDDING_PROVIDER`
(`local` or `openai`, where `openai` means any OpenAI-compatible endpoint, including
Ollama), `EMBEDDING_DIMENSIONS` (set it before the first migration),
`RERANKER_ENABLED`, `READ_ONLY` and `MCP_ALLOWED_HOSTS`.

## License

MIT, see [LICENSE](LICENSE).
