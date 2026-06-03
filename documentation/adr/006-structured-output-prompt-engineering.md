# ADR-006: Structured output and prompt engineering

- Status: Accepted
- Date: 2026-06

## Context

The first prompt was a flat list of rules and the n8n flow returned the raw model
text directly to the client. Two problems emerged while testing:

1. Any internal reasoning the model produced (e.g. an `<analysis>` block) would
   leak to the end user, and free-form text is fragile to parse for flags like
   "should we escalate?".
2. The answer cited source file names (`Fuente: Documentacion 1.pdf`) to the end
   user, exposing internal document names.

## Decision

Adopt **structured JSON output** plus a senior-grade system prompt.

- The system prompt uses sections: persona, grounding guardrails, anti-prompt-
  injection, reasoning/escalation policy, an explicit output contract, and
  **golden examples + bad examples (anti-patterns)** drawn from the real corpus.
- The model must return a single JSON object: `analysis` (hidden reasoning),
  `answer` (user-facing message), `sources` (files used, internal only),
  `answered` (bool), `escalate` (bool).
- Reliability is enforced with OpenAI `response_format: { type: "json_object" }`.
- Retrieved context is injected inside `<contexto>` tags; conversation history is
  passed as real chat messages.
- `Format Response` parses the JSON and returns to the client **only** the
  `answer`, `escalated` and `session_id`. `analysis` and `sources` stay server-side
  (logged as provenance), never sent to the client.

## Consequences

- Positive: deterministic machine-parseable output; hidden chain-of-thought never
  leaks; escalation is model-driven and consistent; few-shot good/bad examples
  sharpen grounding and tone; internal document names are not exposed to users.
- Negative: slightly more output tokens (the `analysis` field) and a hard JSON
  contract the prompt must keep; a JSON-parse fallback is required.
- Mitigation: `Format Response` falls back to raw text if parsing ever fails, and
  to a safe escalation message if the LLM call errors.
