# ADR-003: Hybrid search (dense embeddings + TF-IDF)

- Status: Accepted
- Date: 2026-06

## Context

Pure semantic search can miss exact lexical matches (error codes, product names,
identifiers), while pure keyword search misses paraphrases. Support questions
contain both natural language and exact tokens (e.g. error IDs).

## Decision

Combine two retrievers and fuse their normalized scores:

- Dense: OpenAI `text-embedding-3-small` + cosine similarity.
- Sparse: TF-IDF over the same chunks + cosine similarity.
- Fusion: `score = alpha * dense + (1 - alpha) * sparse` (`HYBRID_ALPHA`).
- `top_k` results are returned only if they pass `min_score` (`MIN_SCORE`).

`min_score` is the anti-hallucination gate: below it, `has_context = false`.

## Consequences

- Positive: robust to both paraphrases and exact-token queries; the threshold gives
  a principled "I don't know" signal that the prompt layer relies on.
- Negative: two indexes to build/maintain; `alpha` and `min_score` need tuning.
- Tuning: both are configurable via environment variables, so they can be adjusted
  per corpus without code changes.
