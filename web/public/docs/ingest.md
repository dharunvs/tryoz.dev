# Oz: Ingest

## Run flow

1. Partial clone at the tag (blobs over 1 MB are never downloaded).
2. Verify the checked-out commit matches the pin.
3. Parse Markdown/MDX into heading-aware prose and code chunks.
4. Embed in batches and swap the snapshot in one transaction.

## Safeguards

- Preflight reports record commit, blob IDs and a manifest digest before content is read.
- Oversized repositories need explicit approval.
- A sync manifest removes deleted or renamed pages.
- Public deployments are read-only.

## Add a version

```bash
python -m scripts.ingest_source https://github.com/fastapi/fastapi \
  --name fastapi --id fastapi@0.115.0 --branch 0.115.0 \
  --expected-commit 40e33e492dbf4af6172997f4e3238a32e56cbe26 \
  --include-glob 'docs/en/docs/**/*.md'
```
