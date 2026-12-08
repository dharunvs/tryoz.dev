# Oz: MCP

- Endpoint: `https://tryoz.dev/mcp/` (streamable HTTP, stateless)
- Local: `python -m app.mcp.server` (stdio)
- Auth: none on the public read-only server

## Tools

- `list_libraries()`: indexed libraries with versions (newest first) and chunk counts.
- `search_docs(query, library, version?, limit?)`: top passages from that exact version, reranked, each with heading path and commit-pinned source link. `limit` defaults to 5, max 10.

## Client configurations

Claude Code: `claude mcp add --transport http oz https://tryoz.dev/mcp/`

Cursor / Windsurf (`~/.cursor/mcp.json`):

```json
{ "mcpServers": { "oz": { "url": "https://tryoz.dev/mcp/" } } }
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.oz]
url = "https://tryoz.dev/mcp/"
```

VS Code (`.vscode/mcp.json`):

```json
{ "servers": { "oz": { "type": "http", "url": "https://tryoz.dev/mcp/" } } }
```
