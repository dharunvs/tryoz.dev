# Oz: REST API

OpenAPI reference: `/api/docs`.

## GET /libraries

```bash
curl https://tryoz.dev/libraries
```

## GET /search

```bash
curl -G https://tryoz.dev/search --data-urlencode 'query=background tasks' \
  -d library=fastapi -d version=0.95.0 -d limit=5
```

- `query` (required, up to 2,000 chars)
- `library`, e.g. `fastapi`
- `version`: tag (`0.115.0` / `v0.115.0`) or commit prefix (7+ chars); defaults to newest
- `mode`: `hybrid` (default), `dense`, `lexical`
- `rerank`: `true` (default) / `false`
- `limit`: 1–20

## Errors

- 404: unknown library or version; the message lists available versions
- 422: invalid parameters
- 503: embedding model or reranker unavailable
