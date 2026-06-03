# ADR-004: Chat memory and human escalation (MVP vs production)

- Status: Accepted
- Date: 2026-06

## Context

The deliverable is a chatbot, but a stateless webhook treats every message in
isolation. Follow-up questions ("now the first one", "what about that error?")
need conversation context. Separately, some situations should not be handled by
the bot: abusive input, repeated unresolved questions, or explicit requests for a
human. The test does not mandate either, but both are realistic concerns.

## Decision

**Memory (MVP):** the client passes `session_id` and a `history` array
(`{role, content}`) in the webhook body. n8n injects `history` into the OpenAI
`messages`, so the LLM resolves references. State lives client-side for the MVP.

**Escalation (MVP):** `Prepare Input` detects intent keywords (humano, agente,
operador, reclamo...) and sets `wantsHuman`. The model decides escalation with
strict semantics and returns an `escalated` flag with precise meaning:

- `escalated = true` only when escalation is actually warranted: the user
  explicitly asks for a human/agent, there is abuse/insults, or the issue is
  unresolved after attempting to help. The reply confirms the hand-off directly.
- `escalated = false` when the assistant merely *offers* the option (e.g. an
  out-of-domain / no-information case). The offer lives in the text; the flag stays
  false until the user confirms.

**On the `escalated` flag being "just a state".** This is intentional. The flag is
the **integration seam**: it decouples the *decision* to escalate (made here) from
the *action* of escalating (done by a downstream system). The MVP deliberately does
not implement the action, only emits a well-defined, machine-readable signal:

- `answer` is the experience layer (what the human reads).
- `escalated` is the machine-to-machine signal a consumer (frontend, CRM, ticketing)
  would read to trigger the real hand-off.

Keeping the flag is stronger than removing it: it documents the contract where a
real escalation system plugs in, instead of leaving escalation as a purely cosmetic
sentence.

## Consequences

- Positive: real conversational behavior and a safety valve, implemented simply;
  shows the problems were considered; the output contract exposes a clean escalation
  hook with unambiguous semantics.
- Negative: client-managed history is not durable; keyword detection is shallow; the
  `escalated` flag currently only signals (no side effect yet).
- Production evolution:
  - Memory: persist per `session_id` in Redis/Postgres; summarize long histories;
    add query rewriting so follow-ups are retrievable, not only resolvable from history.
  - Escalation action: when `escalated = true`, a downstream step would create a
    ticket (e.g. Zendesk/Jira/Freshdesk), push to a live-agent queue (Slack/email),
    attach the `session_id` + conversation transcript, and return the ticket id to
    the user. Add rate limiting per session/IP and sentiment/abuse classification
    (OpenAI Moderation API) instead of keyword matching.
