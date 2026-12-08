# Retrieval evaluation

Corpus: `fastapi/fastapi` docs at `0.115.0` (commit `40e33e492dbf`), indexed as source `fastapi@0.115.0`. 40 questions, each with one expected document (and heading where given).

Models: embeddings `BAAI/bge-small-en-v1.5` (local), reranker `Xenova/ms-marco-MiniLM-L-6-v2`.

| Configuration | Recall@1 | Recall@5 | MRR | p50 latency |
|---|---:|---:|---:|---:|
| Dense (vector only) | 72% | 90% | 0.790 | 24 ms |
| Lexical (Postgres full-text only) | 48% | 75% | 0.580 | 11 ms |
| Hybrid (dense + full-text, RRF) | 70% | 88% | 0.775 | 42 ms |
| Hybrid + cross-encoder rerank | 75% | 92% | 0.829 | 803 ms |

## Version scoping

Share of top-5 passages that came from a *different* FastAPI version than the one asked about:

| Search | Wrong-version passages |
|---|---:|
| Unscoped (all versions mixed) | 64% |
| Scoped to the requested version | 0% |

_Generated 2026-12-08 by `python -m eval.evaluate --compare`._
