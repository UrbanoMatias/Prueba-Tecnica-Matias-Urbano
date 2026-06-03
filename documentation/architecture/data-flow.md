# Data Flow

Two phases: offline (build the index once) and online (answer each question).

## Offline — ingestion and indexing

```mermaid
flowchart LR
    Docs["docs/ (txt, md, json, pdf)"] --> Load["Load (registry + loaders)"]
    Load --> Clean["Clean (ftfy, NFC, whitespace)"]
    Clean --> Chunk["Chunk (format-aware + canonical text)"]
    Chunk --> JSONL["data/chunks.jsonl"]
    JSONL --> Embed["OpenAI embeddings"]
    Embed --> NPY["data/embeddings.npy"]
    JSONL --> TFIDF["TF-IDF vectorizer"]
    TFIDF --> PKL["data/tfidf_vectorizer.pkl"]
```

Commands:
- `python scripts/ingest_docs.py` -> `data/chunks.jsonl`
- `python scripts/build_index.py` -> `embeddings.npy`, `tfidf_vectorizer.pkl`, `index_meta.json`

## Online — query

```mermaid
flowchart LR
    Q["User question"] --> N8N["n8n webhook"]
    N8N --> Search["POST /v1/search"]
    Search --> Hybrid["dense (cosine) + sparse (TF-IDF) fusion"]
    Hybrid --> TopK["top_k chunks above min_score"]
    TopK --> Prompt["n8n builds grounded prompt"]
    Prompt --> Chat["OpenAI chat"]
    Chat --> Ans["answer to user"]
```

## Key invariants

- Chunks are created once (offline); the query phase only retrieves, never re-chunks.
- The query embedding uses the same model as the chunk embeddings.
- If no chunk passes `min_score`, the API returns `has_context: false` and the LLM
  must not invent documentation facts.
