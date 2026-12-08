# Oz: Evaluation

40 FastAPI 0.115.0 questions, each labelled with the page that answers it (corpus commit `40e33e4`).

| Retrieval | Recall@1 | Recall@5 | MRR | p50 |
|---|---:|---:|---:|---:|
| Full-text only | 48% | 75% | 0.58 | 11 ms |
| Vector only | 72% | 90% | 0.79 | 24 ms |
| Hybrid (RRF) | 70% | 88% | 0.78 | 42 ms |
| Hybrid + rerank | 75% | 92% | 0.83 | 803 ms |

Version leakage: 64% wrong-version passages unscoped, 0% scoped.

Reproduce: `python -m eval.evaluate --compare`
