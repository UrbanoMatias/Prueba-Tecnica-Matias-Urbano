# ADR-001: Custom ingestion pipeline vs LlamaIndex

- Status: Accepted
- Date: 2026-06

## Context

The corpus is small and heterogeneous (`.txt`, `.md`, `.json`, `.pdf`). The test
asks for a "global" solution (no per-file scripts) and values demonstrable skills
in data handling (pandas/numpy) and machine learning (scikit-learn). A framework
such as LlamaIndex or `unstructured` would solve loading and chunking out of the box.

## Decision

Implement a custom, layered ingestion pipeline in plain Python:

- A loader **registry** (dispatch table by extension) instead of `if/elif` chains.
- `PyMuPDF` for PDF extraction (best quality/structure trade-off in our tests).
- `ftfy` + Unicode NFC for encoding repair; conservative denoising.
- Format-aware chunking that maps "one error card = one chunk" and falls back to
  token-based splitting (`tiktoken`) with overlap for long sections.

## Consequences

- Positive: full control, transparent behavior, demonstrates engineering skill,
  no heavy AI-framework dependency, easy to extend (add a loader = add a registry entry).
- Negative: more code to maintain than a framework one-liner.
- Mitigation / evolution: the registry boundary means a framework loader could be
  swapped in later without touching `clean`, `denoise`, or `chunking`.
