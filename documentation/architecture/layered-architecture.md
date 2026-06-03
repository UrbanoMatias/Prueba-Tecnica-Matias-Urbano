# Layered Architecture

The Python codebase follows strict layering. Dependencies point downward only.

```mermaid
flowchart TB
    subgraph presentation [Presentation]
        API["app/api (routes, schemas, deps)"]
        CLI["scripts/ (ingest_docs, build_index)"]
    end
    subgraph domain [Domain]
        ING["app/ingestion (load, clean, denoise, chunk)"]
        IDX["app/indexing (embeddings, search_index, hybrid)"]
    end
    subgraph infra [Infrastructure]
        CFG["app/config.py"]
        MODELS["app/models (RawDocument, Chunk, SearchHit)"]
        COMMON["app/common (logging, text, exceptions)"]
        STORE["app/storage.py (chunk JSONL)"]
    end
    subgraph data [Data]
        DOCS["docs/"]
        DATA["data/"]
    end

    CLI --> ING
    CLI --> IDX
    API --> IDX
    ING --> MODELS
    IDX --> MODELS
    IDX --> STORE
    ING --> COMMON
    IDX --> COMMON
    API --> MODELS
    STORE --> MODELS
```

## Dependency rules

- `api -> indexing -> models`
- `ingestion -> models`, `ingestion -> common`
- `storage -> models` (shared boundary between ingestion output and indexing input)
- Forbidden: `ingestion -> api`, `indexing -> api`, business logic in `main.py` or `routes.py`.

## Module responsibilities

| Module | Responsibility |
|--------|----------------|
| `app/models` | Frozen dataclasses; no I/O or logic |
| `app/config` | Environment-bound settings, single source |
| `app/common` | Logging, shared text utils, domain exceptions |
| `app/ingestion` | Load (registry + loaders), clean, denoise, chunk, `ingest()` |
| `app/indexing` | OpenAI embeddings, TF-IDF, `SearchIndex` (build/save/load/search) |
| `app/storage` | Persist/read chunks as JSONL |
| `app/api` | Pydantic schemas, routes, dependency injection |
| `app/main` | App factory, lifespan (load index), error handlers |
| `scripts` | Thin CLI entrypoints over the domain |
