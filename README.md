# tryoz

Project scaffold for TryOZ.

## Current MVP: hybrid retrieval

The retrieval path stores documentation chunks and embeddings in Postgres + pgvector.
`/search` combines dense vector results with PostgreSQL full-text search using
reciprocal-rank fusion, returning source links and heading paths.

```bash
uv sync --extra dev
cp .env.example .env # set OPENAI_API_KEY and, if needed, EMBEDDING_DIMENSIONS
docker compose up -d postgres
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

The application and Alembic load `.env` automatically. Existing environment
variables take precedence over values in `.env`. Set `EMBEDDING_DIMENSIONS` before
the first migration; it must match the embedding provider output and the database
vector column cannot be resized without a migration.

Call `GET /search?query=how%20do%20dependencies%20work`. Ingest a repository with:

```bash
uv run python scripts/ingest_source.py https://github.com/fastapi/fastapi \
  --name fastapi --branch 0.115.0 \
  --expected-commit 40e33e492dbf4af6172997f4e3238a32e56cbe26 \
  --include-glob 'docs/en/docs/**/*.md'
```

The ingestion pipeline parses Markdown into heading-aware prose and code chunks,
embeds those chunks in batches, and atomically replaces the complete source
snapshot. A source sync manifest records the latest indexed document paths, so
deleted and renamed files cannot leave stale chunks behind.
Reranking and MCP are deliberately deferred.

## Supported `repo_url` source contract

Repository ingestion currently supports `repo_url` sources only. The CLI maps
its fields as follows:

| Field | Required | Contract |
| --- | --- | --- |
| `url` | Yes | A valid Git URL (HTTPS or `file://` for local tests). |
| `name` | Yes | Non-blank display/framework name. |
| `id` | No | Non-blank stable source identifier; defaults to `name`. |
| `branch` | No | Non-blank Git branch or tag; defaults to `master`. |
| `version` | No | Full 40-character Git commit SHA. When set, checkout must match exactly. The CLI exposes this as `--expected-commit`. |
| `include_globs` | No | One or more non-blank, repository-relative patterns. Defaults to `**/*.md` and `**/*.mdx`. |
| `exclude_globs` | No | Repository-relative patterns removed after includes are collected. |

Absolute and parent-directory glob patterns are rejected. Branch, version, and
glob options are incompatible with non-`repo_url` source types.

A successful ingest prints five counts: `discovered` documents, indexed
documents, indexed chunks, `skipped` documents with no indexable chunks, and
`failed` documents. On success `failed=0`; a source, embedding, or persistence
failure produces no success report. Snapshot replacement is idempotent: a
successful re-ingest replaces every chunk for the source ID, updates its sync
manifest, and removes documents absent from the new snapshot in the same
transaction.

## Repository preflights

Repository selection is immutable and reviewable. `POST /sources/preflights`
returns a persisted report with a resolved commit, selected blob IDs, decisions,
limits, and a SHA-256 `manifest_digest`. Start a sync with
`POST /sources/{source_id}/syncs` and `{"preflight_id":"..."}`. A report that
exceeds limits must first be explicitly approved at
`POST /sources/preflights/{preflight_id}/approve`; ingestion then verifies the
stored paths, modes, sizes, and blob IDs at that exact commit before reading
content. Citations are pinned to the commit rather than a moving branch.

## Verification

The end-to-end test starts an isolated `pgvector/pgvector:pg16` container on port
55432, runs `alembic upgrade head`, creates a tiny local Git repository, ingests
it with a deterministic test embedder, and verifies the real `/search` endpoint.
Docker must be running:

```bash
uv run pytest tests/test_search_e2e.py
```

GitHub Actions runs that same suite, so migrations are exercised against a fresh
pgvector database on every change.

### Manual real-provider smoke test

With Docker running, use a disposable local database and a real OpenAI-compatible
embedding key. The embedding dimension must match the selected model.

```bash
export OPENAI_API_KEY='...'
export EMBEDDING_MODEL='text-embedding-3-small'
export EMBEDDING_DIMENSIONS=1536
docker compose up -d postgres
uv run alembic upgrade head
uv run python scripts/ingest_source.py https://github.com/fastapi/fastapi \
  --name fastapi --branch 0.115.0 \
  --expected-commit 40e33e492dbf4af6172997f4e3238a32e56cbe26 \
  --include-glob 'docs/en/docs/**/*.md'
```

Start the server in another terminal with `uv run uvicorn app.main:app --reload`,
then run:

```bash
curl -G http://127.0.0.1:8000/search --data-urlencode 'query=dependencies'
```

Confirm the response contains FastAPI documentation chunks, then stop the local
database with `docker compose down` when finished. Never commit the API key.

## Retrieval-quality evaluation

The initial benchmark corpus is FastAPI `0.115.0`, fixed to commit
`40e33e492dbf4af6172997f4e3238a32e56cbe26`. The checked-in question set names
the expected Markdown path (and, where useful, its heading) for each query.
After ingesting that exact corpus, run the evaluator with the same embedding
provider used for ingestion:

```bash
uv run python eval/evaluate.py --source-id fastapi
```

It writes a machine-readable report to `eval/reports/fastapi-current.json` and
fails when Recall@5 falls below the checked-in `0.80` regression threshold. To
intentionally refresh the baseline after reviewing a retrieval change, use:

```bash
uv run python eval/evaluate.py --source-id fastapi --write-baseline
```

The baseline records the corpus revision, evaluator settings, and per-question
outcomes; do not refresh it for an unpinned source revision.
