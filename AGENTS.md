<!-- journey:instructions:start -->
## Journey

Journey captures meaningful engineering decisions and problem-solving events through Journey MCP.

Call Journey MCP when:
- the developer chooses between meaningful alternatives;
- the developer rejects an approach or changes direction;
- a meaningful implementation problem or blocker is discovered; or
- a previously recorded problem is resolved.

Do not record routine implementation details or every code change. Do not record autonomous agent implementation choices as developer decisions. The coding agent decides whether an event is meaningful enough to record.

Preserve provenance: never invent reasoning for the developer. If the agent proposed an approach and the developer merely approved it, record the agent as the initiator and the developer as the decision maker; do not attribute the agent's reasoning to the developer.
<!-- journey:instructions:end -->

## Running TryOZ locally

1. Create `.env` from `.env.example` and configure the embedding provider. For
   the Tailscale Ollama instance, use `OPENAI_BASE_URL=http://100.107.87.105:11434/v1`,
   `EMBEDDING_MODEL=nomic-embed-text`, and `EMBEDDING_DIMENSIONS=768`.
2. Start Postgres on port 55432 and apply migrations:
   `docker compose up -d postgres && uv run alembic upgrade head`.
3. Start the web app: `uv run uvicorn app.main:app --reload`.
   It is available at `http://127.0.0.1:8000`.

Keep this section up to date whenever the local startup process changes.
