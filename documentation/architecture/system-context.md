# System Context

The assistant answers support questions grounded in internal documentation. It
combines an n8n workflow (orchestration), a Python FastAPI service (retrieval),
and the OpenAI API (embeddings + chat generation).

```mermaid
flowchart LR
    User["User / Client"] -->|"POST question"| N8N["n8n Workflow (Webhook)"]
    N8N -->|"POST /v1/search"| API["FastAPI Search Service"]
    API -->|"embed query"| OpenAIEmb["OpenAI Embeddings"]
    API -->|"ranked chunks"| N8N
    N8N -->|"chat completion"| OpenAIChat["OpenAI Chat"]
    OpenAIChat -->|"answer"| N8N
    N8N -->|"JSON answer"| User
    API -.->|"reads"| Data["data/ index artifacts"]
```

## Responsibilities

| Component | Responsibility |
|-----------|----------------|
| n8n | Receive webhook, validate input, call search, build prompt, call OpenAI, escalate, respond |
| FastAPI | Embed query, hybrid retrieval over indexed corpus, return ranked chunks |
| OpenAI Embeddings | Vectorize chunks (offline) and queries (online) |
| OpenAI Chat | Generate the natural-language answer grounded in retrieved chunks |
| Local files | `docs/` (corpus), `data/` (chunks, embeddings, TF-IDF, metadata) |

## Boundaries

- Retrieval (Python) and generation (OpenAI via n8n) are separate concerns.
- The index is built offline; the API only loads and queries it.
- No external vector database; everything runs locally.
