Started with basic template and context7 inspired ingestion flow.

```txt
Ingestion:
Docs / Repo / llms.txt
-> Structural parsing
-> Code and prose chunking
-> Stack/version metadata extraction
-> Embeddings
-> Postgres + pgvector
```

Instead of multiple sources, initially starting with github repo.
Idea is, after normalization all goes through same pipeline.
So basically just need an adapter for different sources

Initial idea for retrieval

```txt
Retrieval:
Agent query
-> Stack aware filtering
-> BM25 retrieval + dense retrieval
-> Reciprocal Rank Fusion (RRF)
-> Reranking
-> Relevant context
-> MCP response
```

I want to keep the tech stack simple initially.

```txt
Backend - Python + FastApi
DB - Postgres + SqlAlchemy + Alembic + pgvector
MCP - FastMcp
Pydantic, pytest
```

---

Choosing [https://github.com/fastapi/fastapi](https://github.com/fastapi/fastapi) as first ingestion github repo

---

During source extraction, realized some things on what to scan in a github repo.
Like globally for **.md and **.mdx?
Not all md files are relevant docs, there can be SKILLS.md, DESIGN.md, AGENTS.md and much more.
So for now decided to add `include_globs` and `exclude_globs` which defaults to `include_globs=["**/*.md", "**/*.mdx"]`, as it is fully deterministic for now.
Later planning to add an intelligence layer to decide which documents to consider and track.

---

I missed the normalizer in my initial high level flow.
So adding it now after testing the parser's output using this doc:
[https://github.com/fastapi/fastapi/blob/master/docs/en/docs/advanced/additional-responses.md](https://github.com/fastapi/fastapi/blob/master/docs/en/docs/advanced/additional-responses.md)

Also changing structural parsing to source specific parsing, then normalizing to a common document. This is so that the same format can support all source types.

```txt
Ingestion:
Docs / Repo / llms.txt
-> Source specific parsing
-> Normalizing
-> Code and prose chunking
-> Stack/version metadata extraction
-> Embeddings
-> Postgres + pgvector
```

---

Here’s a scoped breakdown for each MVP workstream. Annotation 1

### 1. Real end-to-end verification

1. Add a local test fixture that starts PostgreSQL with pgvector.
2. Run Alembic migrations against that database in CI/tests.
3. Create a deterministic fake embedding provider for end-to-end API testing.
4. Ingest a small fixture repository and assert `/search` returns the expected chunk.
5. Run one documented manual smoke test with a real embedding API key.

### 2. Correct repository synchronization

1. Add a source-level record or sync manifest identifying the latest indexed document paths.
2. Record all discovered paths during a repository ingest.
3. Delete chunks for paths previously indexed but absent from the new source snapshot.
4. Ensure document replacement and stale-chunk deletion commit atomically.
5. Add tests for a deleted file and a renamed file after re-ingestion.

### 3. Retrieval-quality evaluation

1. Choose one initial documentation repository and ingest a fixed revision.
2. Create 20–50 representative developer questions.
3. For each question, record an expected document path and optionally heading.
4. Implement a minimal evaluator that runs searches and calculates Recall@k.
5. Add a baseline report and a pass threshold for regressions.

### 4. Automated repository-source tests

1. Replace the manual `test_repository_source.py` script with pytest tests.
2. Build a tiny local Git fixture repository during the test.
3. Test branch selection and resulting source URLs/commit metadata.
4. Test include and exclude glob behavior, including empty files.
5. Test clone/invalid-source failures produce `RepositorySourceError`.

### 5. Database failure handling

1. Define a small persistence-error hierarchy for database query and write failures.
2. Translate database connectivity/query failures in the search API into a stable `503`.
3. Translate failed ingestion persistence into clear CLI output and a non-zero exit.
4. Ensure transactions roll back after any failed document replacement.
5. Add tests that simulate query and commit failures.

### 6. Supported-source contract

1. Document the supported `repo_url` input fields: URL, source ID, name, branch, version, and globs.
2. Specify defaults and constraints, including Markdown/MDX glob defaults.
3. Define what constitutes a successful ingest report: discovered, indexed, skipped, and failed counts.
4. Document expected idempotency and stale-document behavior.
5. Add validation tests for invalid URLs, source types, blank identifiers, and incompatible options.

---

Concept for Minimal MVP UI screens

1. Sources list
   Shows every indexed repository, status, last successful sync, pinned revision, document/chunk counts, and quick actions: Search, Sync, Edit, Delete.
2. Add source
   A focused form for:
   - Repository URL
   - Display name / source ID
   - Branch or tag
   - Optional commit SHA pin
   - Include/exclude glob patterns
     Validate the repository and show the resolved commit before starting ingestion.
3. Ingestion progress / run detail
   A live or refreshable status page: cloning → discovering files → chunking → embedding → persisting. Show counts, elapsed time, errors, and a cancel/retry action.
4. Source detail
   The source’s current configuration and index health: latest indexed commit, manifest timestamp, document/chunk counts, recent ingestion runs, and actions to sync or edit.
5. Search playground
   A search box scoped to one or all sources, result cards with heading/path/source URL, relevance score, and enough chunk text to judge quality. This is vital for verifying that an ingestion actually produced useful retrieval.
6. Failure / empty-state views
   Clear recovery screens for invalid Git URLs, inaccessible/private repos, no matching docs, embedding-key failures, and failed syncs.
   A sensible navigation is:

```
Sources ── Add source ── Ingestion run ── Source detail
   │                                      │
   └────────────── Search playground ─────┘
```

I would defer dashboards, user/team management, crawler configuration, and analytics until this loop works smoothly: add repository → index it → confirm status → search it → re-sync it.

---

Build only the screen below.
Use DESIGN.md
Do not build any other screens.
Wire up the ui with required backend functionality

Screens already built:
Sources list screen
Add source screen
Ingestion progress / run detail screen

## Sources list

Scope: Browse all documentation sources and their latest ingestion state. Provide entry points to add, inspect, sync, edit, and remove a source.
Goal: Let an operator immediately answer: “What is indexed, what is currently running, and what needs attention?”
Edge cases:

- No sources yet: show an onboarding empty state with “Add source.”
- A source has never completed a sync: label it Not indexed, not Failed.
- A sync is stale or interrupted: retain the last successful index but clearly mark the current sync as failed/stale.
- Long source names, inaccessible repository URLs, missing commit metadata.
- Destructive deletion: require confirmation and explain whether indexed chunks are also removed.
- Concurrent sync request: disable “Sync now” or offer “Already queued.”
  Backend integrations:
- GET /sources?status=&cursor= — paginated source summaries.
- POST /sources — create source configuration.
- POST /sources/{id}/syncs — trigger a new ingestion job.
- DELETE /sources/{id} — delete source configuration and optionally chunks.
- Read the existing source_sync_manifests and chunk counts for last-sync/index statistics.
- Requires new persistent sources and ingestion_runs tables; the current repository stores chunks and sync manifests but not source configuration or job history.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ TryOZ                                                    [Search docs] [User] │
├───────────────┬─────────────────────────────────────────────────────────────┤
│               │ Sources                                      [+ Add source] │
│  SOURCES      ├─────────────────────────────────────────────────────────────┤
│  • All (4)    │ ┌─────────────────────────────────────────────────────────┐ │
│  • Active (3) │ │ FastAPI                                      ● Indexed  │ │
│  • Failed (1) │ │ github.com/fastapi/fastapi · branch: 0.115.0             │ │
│               │ │ Last sync: 8 min ago · 114 docs · 821 chunks             │ │
│  SEARCH       │ │ [Search this source]  [Sync now]  [•••]                  │ │
│  • Playground │ └─────────────────────────────────────────────────────────┘ │
│               │                                                             │
│               │ ┌─────────────────────────────────────────────────────────┐ │
│               │ │ Internal API docs                           ◌ Syncing   │ │
│               │ │ github.com/acme/api · branch: main                        │ │
│               │ │ Discovering files · 68 / 201 · Started 2 min ago         │ │
│               │ │ [View progress]                         [Cancel]         │ │
│               │ └─────────────────────────────────────────────────────────┘ │
│               │                                                             │
│               │ ┌─────────────────────────────────────────────────────────┐ │
│               │ │ Legacy SDK                                  ! Failed    │ │
│               │ │ Could not authenticate with the repository.              │ │
│               │ │ [View error]                              [Retry]        │ │
│               │ └─────────────────────────────────────────────────────────┘ │
└───────────────┴─────────────────────────────────────────────────────────────┘
```

---

## Add source

Scope: Configure one Git documentation repository for ingestion. Start with the fields already supported by the CLI: URL, name, source ID, branch/tag, commit pin, and include/exclude globs.
Goal: Turn a valid repository into a safe, reproducible ingestion request with minimal operator knowledge.
Edge cases:

- Invalid, unsupported, inaccessible, private, or empty Git repositories.
- Branch/tag does not exist; pinned SHA is not 40 characters or does not match the checked-out ref.
- Duplicate source ID or duplicate repository configuration.
- No files match the include/exclude patterns.
- Very large repositories or a glob that matches non-documentation content.
- Git URL containing credentials: never return or log credentials.
- A user abandons the form after validation; do not create partial sources unless explicitly saved as a draft.
  Backend integrations:
- POST /sources/validate — clone/fetch shallowly, resolve ref, preview matching file count and resolved commit; does not embed or persist chunks.
- POST /sources — persist the configuration.
- POST /sources/{id}/syncs — enqueue initial ingestion after save.
- Reuse the existing Source schema and repository loader, but expose their validation through API-safe errors.
- Add server-side URL safety controls: allowed Git protocols, host allowlist/denylist as needed, SSRF protections, clone size/time limits.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ← Sources / Add source                                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ Add a documentation source                                                   │
│ Index a Git repository so its documentation is searchable by your agents.   │
│                                                                             │
│ Repository URL *                                                            │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ https://github.com/fastapi/fastapi                                       │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Display name *                     Source ID                                │
│ ┌────────────────────────────┐    ┌──────────────────────────────────────┐ │
│ │ FastAPI                    │    │ fastapi                              │ │
│ └────────────────────────────┘    └──────────────────────────────────────┘ │
│                                                                             │
│ Branch or tag                       Pin exact commit (optional)             │
│ ┌────────────────────────────┐    ┌──────────────────────────────────────┐ │
│ │ 0.115.0                    │    │ 40e33e...                            │ │
│ └────────────────────────────┘    └──────────────────────────────────────┘ │
│                                                                             │
│ Include documentation files                                                  │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ docs/en/docs/**/*.md                                                     │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│                              [Cancel]   [Validate repository]  [Start sync] │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Ingestion progress / run detail

Scope: Track a single ingestion run from validation through clone, document discovery, chunking, embeddings, and atomic database persistence.
Goal: Make a long-running operation observable, diagnosable, and recoverable without terminal access.
Edge cases:

- A browser refreshes or disconnects while a run continues.
- Provider/API rate limits, timeouts, invalid embeddings, database connection loss, or a failed atomic write.
- Cancellation before persistence versus cancellation during persistence; the prior successful snapshot must remain searchable.
- A run finishes after a newer run begins; do not let an older run overwrite a newer successful snapshot.
- Zero matching or zero indexable documents: represent as a completed run with a clear warning, not a silent success.
- Partial processing must never be shown as a completed index.
  Backend integrations:
- GET /sources/{id}/syncs/{runId} — status, phase, timestamps, counters, errors, resolved commit.
- GET /sources/{id}/syncs/{runId}/events — Server-Sent Events or WebSocket stream for live progress.
- POST /sources/{id}/syncs/{runId}/cancel — cancellation request.
- A durable job runner/queue is required; the current synchronous CLI pipeline should run as a background worker.
- Persist ingestion_runs, progress events, and an idempotency/lock key per source. Reuse IngestionPipeline for actual processing

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ← Sources / FastAPI / Sync #18                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│ Syncing FastAPI                                             ● In progress    │
│ github.com/fastapi/fastapi · 0.115.0 · commit 40e33e...                     │
│                                                                             │
│ ───────────────●─────────────────────────────────────────────────────────  │
│ Clone          Discover          Chunk + embed                    Persist    │
│                                                                             │
│ Discovered: 114 files     Processed: 78 files     Chunks: 526               │
│ Elapsed: 01:42                                                          68% │
│                                                                             │
│ Recent activity                                                             │
│  12:04:31  Embedded docs/en/docs/tutorial/dependencies.md                   │
│  12:04:28  Chunked docs/en/docs/tutorial/security.md                        │
│  12:04:20  Discovered 114 matching Markdown files                           │
│                                                                             │
│                                                [Cancel sync]  [Refresh]     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Source detail

Scope: Show the active source configuration, current indexed revision, latest successful sync, history, and source-level actions.
Goal: Give operators one trustworthy record for a source and make it easy to confirm exactly what documentation search is using.
Edge cases:

- Configuration changes after the last index: clearly show Configuration changed — re-sync required.
- The source’s branch advances but the index is pinned to an older resolved commit.
- A prior index exists but the latest sync failed: preserve and identify the last successful revision.
- Edit to source ID: either prohibit it after ingestion or perform a careful migration of chunks/manifests.
- Deleting a source with active/queued syncs: cancel jobs first.
  Backend integrations:
- GET /sources/{id} — source config, current indexed revision, counts, and health summary.
- PATCH /sources/{id} — modify source config.
- GET /sources/{id}/syncs — paginated ingestion history.
- POST /sources/{id}/syncs and DELETE /sources/{id}.
- Current SourceSyncManifest supplies synced paths/timestamp; add source configuration and run-history persistence.

---

## Search playground

Scope: Interactive human-facing search over one or more indexed sources, rendering result metadata and source links.
Goal: Validate search quality after ingestion and provide a simple fallback interface before MCP/client integrations exist.
Edge cases:

- Empty query, no results, source has not been indexed, or selected source was deleted.
- Query embedding provider is unavailable: show a retryable service error.
- Result source URL is unavailable or the repository is private.
- A result is from a now-superseded index during/after synchronization; expose revision metadata if reproducibility matters.
- Large snippets, code-heavy chunks, unsafe rendered Markdown, and copied content.
- Cross-source search may be confusing if sources represent different versions; show source/version prominently.
  Backend integrations:
- Extend existing GET /search with source_id, optional version, limit, and pagination/cursor semantics as needed.
- The current endpoint already provides hybrid results, source URLs, heading paths, and safe error mapping.
- Add source-aware filtering in the repository query; app/retrieval/filters.py is currently empty.
- GET /sources for the scope selector.
- Optional: record anonymized query/result-click events only if retrieval analytics is explicitly desired.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Search playground                                                            │
├─────────────────────────────────────────────────────────────────────────────┤
│ Search within: [All sources ▾]                                               │
│ ┌─────────────────────────────────────────────────────────┐ [Search]       │
│ │ How do dependencies work?                                │                │
│ └─────────────────────────────────────────────────────────┘                │
│                                                                             │
│ 3 results                                                                   │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Dependencies                                              FastAPI · 0.92  │ │
│ │ docs/en/docs/tutorial/dependencies/index.md                              │ │
│ │ FastAPI provides a simple but powerful dependency injection system…      │ │
│ │ [Open source]  [Copy excerpt]                                            │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Classes as dependencies                                    FastAPI · 0.87 │ │
│ │ docs/en/docs/tutorial/dependencies/classes-as-dependencies.md            │ │
│ │ …                                                                         │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

---

---

The ingestion should become a deterministic, explainable pipeline that selects canonical documentation before embedding anything. LLM analysis can be added later as an optional enhancement, but it should never control the basic ingestion path.

## Deterministic flow

```text
Validate source
    ↓
Resolve immutable commit
    ↓
Build repository inventory
    ↓
Detect documentation systems
    ↓
Resolve language and version
    ↓
Select and exclude files
    ↓
Generate selection report
    ↓
Enforce safety limits
    ↓
Parse and chunk incrementally
    ↓
Embed in cancellable batches
    ↓
Validate and atomically persist
```

Every selected or rejected file should have a machine-readable reason.

---

# Phase 1 — Repository inventory and safety

### Planning

Create a reliable inventory before reading or embedding file contents.

Use `git ls-files` against the resolved commit instead of recursively globbing the working directory. This naturally excludes untracked build products and avoids filesystem surprises.

### Scope

- Resolve branch/tag to a commit SHA.
- Check repository size before cloning.
- Perform shallow, blob-filtered clone.
- Inventory tracked files.
- Normalize repository-relative paths.
- Record:
  - Path
  - Extension
  - File size
  - Git blob SHA
  - Symlink status
- Detect repository metadata:
  - `mkdocs.yml`
  - `conf.py`
  - `docusaurus.config.*`
  - `sidebars.*`
  - VitePress configuration
  - `llms.txt`
  - `SKILL.md`
  - Root README
- Reject unsafe or unsupported entries.

### Acceptance criteria

- Every tracked file appears at most once.
- Resolved commit SHA is persisted.
- Inventory produces the same output for the same commit.
- No embedding provider is called during inventory.
- Oversized repositories fail before downloading unnecessary blobs.
- Symlinks cannot escape the repository.

### Test cases

- Repository with Markdown, MDX and RST files.
- Repository with spaces and Unicode in paths.
- Branch, tag and fixed-commit ingestion.
- Shallow clone resolves the expected commit.
- Untracked and ignored files are absent.
- Git submodule entries are identified but not followed.
- Duplicate paths cannot enter the inventory.

### Edge cases

- Empty repository.
- Default branch is not `main` or `master`.
- Repository uses Git LFS.
- Broken or circular symlinks.
- Submodules containing documentation.
- Very large individual files.
- Repository changes while being inspected—the resolved SHA remains authoritative.

---

# Phase 2 — Documentation-system, language and version detection

### Planning

Detect canonical documentation using explicit configuration and repository structure. Avoid treating all Markdown as documentation.

Detection precedence:

1. User-supplied include/exclude patterns.
2. Documentation framework configuration.
3. Navigation manifests and indexes.
4. Conventional documentation directories.
5. Root README as a safe fallback.

### Scope

Implement deterministic detectors:

- MkDocs:
  - Read `docs_dir`.
  - Prefer files referenced by `nav`.
- Docusaurus:
  - Read configured docs path.
  - Parse sidebars when statically representable.
- Sphinx:
  - Locate `conf.py`.
  - Resolve source directory and `toctree` entries.
- VitePress:
  - Detect `.vitepress` and adjacent documentation root.
- Generic candidates:
  - `docs/`
  - `documentation/`
  - `website/docs/`
  - `site/docs/`
  - Root `README.md`

Language handling:

- Prefer explicitly configured language.
- If sibling locale directories exist, prefer `en`, `en-US`, or `en_GB`.
- Do not classify arbitrary two-letter directories as languages unless several locale siblings exist or locale configuration confirms them.
- Include nonlocalized shared pages when appropriate.

Version handling:

- Prefer `current`, `latest`, `stable`, or unversioned docs.
- Use framework configuration to determine the active version.
- Exclude semver directories, `archive`, `old`, `legacy`, and `deprecated` when a current tree exists.
- Do not exclude a versioned directory if it is the repository’s only documentation.

### Acceptance criteria

- FastAPI selects its canonical English documentation rather than every translation.
- Framework-declared documentation roots override naming heuristics.
- Explicit user globs always override automatic detection.
- Selection is deterministic for the same inventory.
- Detection returns a structured explanation.
- No LLM is required.

Example:

```json
{
  "strategy": "framework_config",
  "documentation_system": "mkdocs",
  "roots": ["docs/en/docs"],
  "language": "en",
  "version": "current",
  "confidence": "high",
  "evidence": [
    "mkdocs.yml found",
    "English locale tree found",
    "22 sibling locale trees excluded"
  ]
}
```

### Test cases

- FastAPI-style `docs/en/docs`.
- Ordinary repository with only `docs/`.
- MkDocs with custom `docs_dir`.
- Docusaurus with versioned documentation.
- Sphinx with nested `toctree`.
- Root README-only repository.
- Documentation spread across two configured roots.
- Explicit globs overriding detected roots.
- `en`, `fr`, `ja` sibling trees.
- Repository whose directory named `go` is source code, not a locale.

### Edge cases

- Malformed configuration files.
- Dynamic JavaScript-based Docusaurus configuration.
- Multiple documentation frameworks.
- Documentation configuration points to a missing directory.
- English documentation stored at the root while translations are localized.
- Only archived/versioned documentation exists.
- Monorepo containing multiple independently documented packages.

For monorepos, return multiple documentation units rather than merging everything blindly.

---

# Phase 3 — File selection, exclusions and preflight report

### Planning

Run selection and size estimation before chunking. The operator should know exactly what will be indexed.

### Scope

Apply exclusions in this order:

1. User exclusions.
2. Paths outside selected documentation roots.
3. Nonselected languages and versions.
4. Standard non-documentation files.
5. Generated, archived and duplicate content.
6. Safety limits.

Default excluded files:

```text
CHANGELOG*
LICENSE*
CODE_OF_CONDUCT*
CONTRIBUTING*
SECURITY*
NEWS*
AUTHORS*
```

These defaults should be configurable because some libraries may want them indexed.

Default excluded directories:

```text
.git/
.github/
node_modules/
vendor/
dist/
build/
coverage/
archive/
archived/
deprecated/
legacy/
old/
```

Produce a preflight report containing:

- Selected file count.
- Rejected file count.
- Total bytes.
- Estimated chunks and embedding calls.
- Selected roots, language and version.
- Warnings.
- Sample selected and excluded paths.
- A reason for every decision.

Introduce safety limits, for example:

- Maximum file size.
- Maximum selected files.
- Maximum total bytes.
- Maximum estimated chunks.
- Maximum estimated embedding requests.

Exceeding a limit should pause the sync for review, not silently truncate it.

### Acceptance criteria

- No embeddings begin before preflight succeeds.
- A 1,656-file accidental selection is stopped before processing.
- Preview and ingestion use the exact same selection manifest.
- Every exclusion has a reason code.
- Operators can override automatic selection.
- Overrides are persisted and reproducible.

### Test cases

- Selection below every limit.
- File count exceeds the limit.
- Total bytes exceed the limit.
- One oversized file.
- User explicitly accepts a large selection.
- Content-identical files under different locale paths.
- Excluded file explicitly re-included by user configuration.
- Preview manifest matches the actual ingestion manifest.

### Edge cases

- Thousands of tiny Markdown files.
- One minified/generated Markdown file.
- Files changing between preview and sync.
- Case-sensitive filenames.
- Overlapping include and exclude patterns.
- Empty selected set.
- Duplicate content with legitimate distinct URLs.

---

# Phase 4 — Incremental, cancellable processing

### Planning

Process only the approved selection and avoid repeating work between revisions.

### Scope

- Read files from the resolved commit.
- Parse Markdown, MDX and RST with format-specific parsers.
- Chunk by structural boundaries:
  - Page
  - Heading hierarchy
  - Paragraph
  - Code block
- Calculate content hashes.
- Reuse existing chunks and embeddings when hashes are unchanged.
- Process files through a bounded worker pool.
- Batch embeddings by token count, not only chunk count.
- Check cancellation:
  - Before reading each file.
  - Before parsing each file.
  - Before every embedding batch.
  - Before persistence.
- Persist progress counters after each batch.
- Use atomic snapshot replacement.

### Acceptance criteria

- Cancellation becomes visible within one embedding request.
- Cancelled runs never replace the previous searchable snapshot.
- Unchanged documents are not re-embedded.
- Deleted and renamed files cannot leave stale chunks.
- Failed batches can retry without restarting the entire sync.
- Progress uses actual counts rather than simulated percentages.

### Test cases

- Cancellation during parsing.
- Cancellation during embedding.
- Embedding provider timeout.
- Provider returns fewer vectors than requested.
- One malformed document among valid documents.
- Resync with no changes.
- One changed file among 500 unchanged files.
- Deleted and renamed documentation.
- Worker crash before persistence.
- Retry after a transient embedding failure.

### Edge cases

- Rate limits and `Retry-After`.
- Partial provider response.
- Extremely large code block.
- Empty document.
- Encoding errors.
- MDX containing executable JSX.
- Duplicate headings.
- Database connection failure during atomic replacement.

---

# Phase 5 — Validation, quality gates and observability

### Planning

A completed sync should mean the index is usable, not merely that database writes succeeded.

Context7’s full LLM benchmark is valuable but expensive. Start with deterministic validation and add optional LLM evaluation asynchronously.

### Scope

Deterministic validation:

- Selected-file count equals manifest count.
- Every nonempty selected document produced chunks or a recorded skip reason.
- Every stored chunk has an embedding with the correct dimensions.
- No chunk references an excluded path.
- No duplicate `(source, path, chunk_index)` entries.
- Verify representative retrieval using:
  - Document titles
  - Headings
  - Code identifiers
  - Navigation labels

Operational metrics:

- Clone duration.
- Discovery duration.
- Files selected/excluded.
- Parsing duration.
- Embedding duration.
- Cache-hit percentage.
- Provider retries.
- Total chunks and tokens.
- Estimated ingestion cost.
- Cancellation latency.

Optional asynchronous quality benchmark:

- Generate questions after the index is already searchable.
- Score retrieval separately from ingestion success.
- Never block publication of a valid index on the benchmark.

### Acceptance criteria

- Invalid snapshots are never promoted.
- The prior successful index remains searchable during sync.
- Validation failures identify exact documents or chunks.
- Run history records the resolved commit and selection manifest.
- Metrics distinguish discovery, parsing, embedding and persistence time.
- Benchmark failures do not destroy a valid index.

### Test cases

- Successful validation.
- Missing embeddings.
- Wrong embedding dimensions.
- Excluded path accidentally persisted.
- Duplicate chunk indexes.
- Search by exact heading.
- Search by code identifier.
- Failed benchmark after successful ingestion.
- Previous snapshot remains available during a failed resync.

### Edge cases

- All selected documents are empty.
- Parser produces zero chunks.
- Embedding model changes dimensions.
- Selection configuration changes without a new sync.
- Commit disappears after force-push.
- Benchmark generates irrelevant or impossible questions.

## Recommended first implementation boundary

Implement Phases 1–3 first. They directly prevent the 1,656-file failure and do not require a generative model.

The first release should support:

- Git inventory.
- MkDocs, Docusaurus, Sphinx and generic docs-root detection.
- English/current-version resolution.
- Standard exclusions.
- Explainable preflight selection.
- Hard safety limits.
- User override.

Then complete incremental cancellation and validation before considering Context7-style synthetic documentation generation.

---

https://mousediagnostic.com/mouse-polling-rate-test/
https://mousediagnostic.com/blog/mouse-polling-rate-explained/
https://mousediagnostic.com/blog/what-double-click-speed-test-results-mean/
https://mousediagnostic.com/blog/one-click-opens-twice-mouse-or-settings/
https://mousediagnostic.com/de/mouse-polling-rate-test/
https://mousediagnostic.com/es/mouse-polling-rate-test/
https://mousediagnostic.com/id/mouse-polling-rate-test/
https://mousediagnostic.com/pt-br/mouse-polling-rate-test/
https://mousediagnostic.com/ja/mouse-polling-rate-test/
