# ADR-007: Local-first run strategy

- Status: Accepted
- Date: 2026-06

## Context

The deliverable is a technical test that a reviewer must clone, run, and evaluate
quickly. The priority is a frictionless setup: minimal prerequisites, few commands,
no infrastructure to provision, and reproducible results on the reviewer's machine.

## Decision

Run everything locally with a **Python virtual environment** and explicit, ordered
steps:

1. `python -m venv venv` + `pip install -r requirements.txt`
2. `.env` from `.env.example` (only an OpenAI key is required)
3. Build the index offline: `python scripts/ingest_docs.py` then `python scripts/build_index.py`
4. Serve the API: `uvicorn app.main:app`
5. Import the n8n workflow JSON and run `npx n8n`

The index is built **offline** and persisted to `data/`, so the API starts fast and
the search layer has no external dependencies (no database, no vector service). The
API binds to `127.0.0.1` and the n8n workflow targets `127.0.0.1` to avoid IPv6
(`::1`) resolution issues on Windows.

## Consequences

- Positive: a reviewer can go from clone to working system in a handful of commands,
  on any OS, with only Python + Node installed. No containers, brokers, or databases
  to configure. Deterministic and easy to debug.
- Negative: the run is manual (several commands) and single-host; it is not a
  one-command orchestrated deployment.
- Production evolution: package the API and its dependencies for a reproducible,
  one-command startup and deploy to a managed runtime; move the index to a managed
  vector store and the chat state to a managed datastore (see ADR-002 and ADR-004).
  These are deliberately out of scope here to keep evaluation simple.
