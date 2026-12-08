# Oz: Retrieval

## Pipeline

1. Resolve library and version to one indexed snapshot.
2. Embed the query with `BAAI/bge-small-en-v1.5`; take the 50 nearest chunks from pgvector.
3. Take the 50 best Postgres full-text matches (English stemming, any-term match ranked by coverage).
4. Merge with reciprocal-rank fusion (k = 60).
5. Rescore the top 20 with the `ms-marco-MiniLM-L-6-v2` cross-encoder.

Both models run locally on ONNX.

## Version resolution

Without a version, the newest indexed release is used. With three FastAPI versions indexed, unscoped search returns wrong-version passages 69% of the time; scoped search returns none.

## Good queries

- `run code after the response is sent` rather than `BackgroundTasks` alone
- One concept per query
