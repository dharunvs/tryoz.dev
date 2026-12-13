# Deploying Oz to tryoz.dev (AWS EC2)

One small server runs everything with Docker Compose: Caddy (HTTPS), the app
and Postgres with pgvector. The search models run on the CPU inside the app
container.

## 1. Launch the server

- **Instance:** Ubuntu 24.04, `t3.medium` (2 vCPU, 4 GB RAM) or larger, 30 GB disk.
  - The models need about 1.5 GB of memory.
  - Indexing is CPU-heavy, so a `t3.large` makes the first ingest faster. You can downsize afterwards.
- **Security group:**
  - SSH (22) from your own IP only.
  - HTTP (80) and HTTPS (443) from anywhere.
- **Elastic IP:** allocate one and associate it with the instance, so the address survives restarts.

## 2. Point the domain

At your DNS provider, create these records for `tryoz.dev`:

| Type | Name  | Value           |
|------|-------|-----------------|
| A    | `@`   | your Elastic IP |
| A    | `www` | your Elastic IP |

Wait until `dig +short tryoz.dev` returns the IP before step 4. Caddy needs it to get the certificate.

## 3. Install Docker and get the code

```bash
ssh ubuntu@<elastic-ip>
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu && exit   # log in again so the group applies
ssh ubuntu@<elastic-ip>

git clone https://github.com/dharunvs/tryoz.dev
cd tryoz.dev
```

Create `.env` next to `docker-compose.prod.yml`. Compose reads it.

```bash
cat > .env <<EOF
POSTGRES_PASSWORD=$(openssl rand -hex 24)
DOMAIN=tryoz.dev
MCP_ALLOWED_HOSTS=tryoz.dev
READ_ONLY=true
EOF
chmod 600 .env
```

## 4. Start it

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f caddy app   # Ctrl+C to stop following
```

- The first build takes about 5–10 minutes, because it downloads the models into the image.
- Caddy logs `certificate obtained successfully` once HTTPS works.

## 5. Index the docs

The database starts empty. Index each FastAPI version, pinned to the exact
commit the public demo uses. Each takes a few minutes. The commands run inside
the container, so `READ_ONLY` does not block them.

```bash
ingest() {
  docker compose -f docker-compose.prod.yml exec app python -m scripts.ingest_source \
    https://github.com/fastapi/fastapi --name fastapi --id "fastapi@$1" \
    --branch "$1" --expected-commit "$2" --include-glob 'docs/en/docs/**/*.md'
}
ingest 0.95.0  d666ccb62216e45ca78643b52c235ba0d2c53986
ingest 0.115.0 40e33e492dbf4af6172997f4e3238a32e56cbe26
ingest 0.165.2 0124309edd2a59c8413716739e267c4f4e6e2d14
```

## 6. Check it

- Open https://tryoz.dev, `/playground` and `/docs`, and a made-up path to see the 404 page.
- Run a search from the command line:

  ```bash
  curl -sG https://tryoz.dev/search --data-urlencode 'query=dependency with yield' \
    -d library=fastapi -d version=0.95.0 | head -c 400
  ```

- Connect an agent and ask it a FastAPI question:

  ```bash
  claude mcp add --transport http oz https://tryoz.dev/mcp/
  ```

- Confirm that admin writes are refused. This should return 403:

  ```bash
  curl -s -o /dev/null -w '%{http_code}\n' -X POST https://tryoz.dev/sources
  ```

## Updating

```bash
cd tryoz.dev && git pull
docker compose -f docker-compose.prod.yml up -d --build
```

Database migrations run automatically when the app starts. The index lives in
the `postgres_data` volume, so it survives rebuilds.

## Backups

```bash
docker compose -f docker-compose.prod.yml exec -T postgres \
  pg_dump -U tryoz -Fc tryoz > tryoz-$(date +%F).dump
```

Re-running the ingest commands rebuilds the whole index from scratch, so
backups are a convenience, not a necessity.
