# Oz: Quickstart

## Connect an agent

Claude Code:

```bash
claude mcp add --transport http oz https://tryoz.dev/mcp/
```

No account or key is needed for the public server. Other clients: see the MCP page.

## Ask a question

> Using fastapi 0.95.0 docs, how do I declare a dependency with yield?

The public server indexes FastAPI 0.95.0, 0.115.0 and 0.165.2. Call `list_libraries` to see what is available.

## Run your own

```bash
git clone https://github.com/dharunvs/tryoz.dev
cd tryoz.dev
docker compose -f docker-compose.prod.yml up -d --build
```
