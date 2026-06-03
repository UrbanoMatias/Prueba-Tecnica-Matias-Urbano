# RAG Query Sequence

## Happy path (context found)

```mermaid
sequenceDiagram
    participant U as User
    participant N as n8n
    participant P as FastAPI
    participant O as OpenAI Chat

    U->>N: POST question, session_id, history
    N->>N: validate, detect escalation intent
    N->>P: POST /v1/search
    P->>P: embed query + hybrid rank
    P-->>N: results, has_context=true
    N->>O: system prompt + history + context + question
    O-->>N: grounded answer
    N-->>U: answer, sources, session_id
```

## No-context path

```mermaid
sequenceDiagram
    participant U as User
    participant N as n8n
    participant P as FastAPI
    participant O as OpenAI Chat

    U->>N: POST question
    N->>P: POST /v1/search
    P-->>N: results=[], has_context=false
    N->>O: prompt without documentation block
    O-->>N: "No poseo informacion..." + offer escalation
    N-->>U: answer, escalated offer
```

## Error paths

```mermaid
sequenceDiagram
    participant U as User
    participant N as n8n
    participant P as FastAPI

    U->>N: POST question
    alt empty question
        N-->>U: 400 empty_question
    else search service down
        N->>P: POST /v1/search (timeout 10s)
        P--xN: connection error
        N-->>U: 503 search_unavailable + escalate
    end
```
