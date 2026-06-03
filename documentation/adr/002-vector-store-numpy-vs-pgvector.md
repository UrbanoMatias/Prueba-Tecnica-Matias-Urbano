# ADR-002: Local vector store (NumPy + sklearn) vs pgvector/FAISS

- Status: Accepted
- Date: 2026-06

## Context

We need to store chunk embeddings and run similarity search. Options considered:
pgvector (PostgreSQL extension), FAISS, or a local NumPy array with cosine
similarity. The corpus is small (tens of chunks) with no concurrency requirements.

## Decision

Persist artifacts locally and search in-process:

- `data/chunks.jsonl` — chunk text + metadata.
- `data/embeddings.npy` — dense matrix.
- `data/tfidf_vectorizer.pkl` — fitted TF-IDF model.
- `data/index_meta.json` — model + dimensions for integrity checks.

Cosine similarity is computed with NumPy/scikit-learn inside a `SearchIndex` class
exposing `build()`, `save()`, `load()`, `search()`.

## Consequences

- Positive: zero infrastructure, fast for this corpus, fully reproducible, showcases
  numpy/sklearn skills, clean persistence contract.
- Negative: does not scale to large corpora or concurrent writers; loads everything in memory.
- Evolution: the `SearchIndex` interface isolates storage. The same pipeline can
  persist embeddings in `pgvector` or FAISS if corpus size and concurrency grow,
  without changing the API or ingestion layers.
