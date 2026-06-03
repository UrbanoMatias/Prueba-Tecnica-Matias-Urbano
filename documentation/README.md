# Engineering Documentation

Technical design documents for the Support RAG Assistant. Written in English;
the user-facing project README (Spanish) lives at the repository root.

## Index

### Architecture
- [System context](architecture/system-context.md) — actors and external systems.
- [Layered architecture](architecture/layered-architecture.md) — modules and dependency rules.
- [Data flow](architecture/data-flow.md) — offline ingestion vs online query.
- [RAG query sequence](architecture/sequence-rag-query.md) — happy path, no-context, errors.

### Guides
- [Prompt engineering](prompt-engineering.md) — the system prompt explained section by section.

### Architecture Decision Records (ADR)
- [ADR-001: Custom ingestion vs LlamaIndex](adr/001-ingestion-custom-vs-llamaindex.md)
- [ADR-002: Vector store (NumPy/sklearn) vs pgvector](adr/002-vector-store-numpy-vs-pgvector.md)
- [ADR-003: Hybrid search (dense + TF-IDF)](adr/003-hybrid-search-tfidf.md)
- [ADR-004: Chat memory and human escalation (MVP vs production)](adr/004-chat-memory-and-escalation.md)
- [ADR-005: Abuse and content moderation](adr/005-abuse-and-content-moderation.md)
- [ADR-006: Structured output and prompt engineering](adr/006-structured-output-prompt-engineering.md)
- [ADR-007: Local-first run strategy](adr/007-local-first-run-strategy.md)

## Coding standards

- Strict layering: `api -> indexing -> models`, `ingestion -> models`. Never `ingestion -> api`.
- Single config source (`app/config.py`). No scattered `os.getenv`.
- `logging` everywhere (no `print`). Domain exceptions mapped to HTTP codes in the API layer.
- Type hints and docstrings (English) on public functions; Pydantic schemas drive Swagger.
- Per-file checklist: correct layer, downward dependencies only, single responsibility,
  robust to empty/malformed input, no needless duplication, no premature abstraction.
