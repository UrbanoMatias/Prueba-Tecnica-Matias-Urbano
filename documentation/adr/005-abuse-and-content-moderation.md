# ADR-005: Abuse and content moderation

- Status: Accepted (documented; not implemented in the MVP)
- Date: 2026-06

## Context

A support chatbot will inevitably receive abusive, offensive, or manipulative
input (insults, harassment, attempts to overload or "jailbreak" the bot). The
technical test does not require handling this, but a production assistant must
deal with it gracefully and safely. We need a defined policy even if the MVP does
not implement the full mechanism.

## Decision

For the MVP we **do not** add a moderation layer; we rely on the system prompt
asking the model to stay empathetic and professional, plus the existing keyword
escalation (a message asking for a human is escalated directly). We document the
production approach here so the design intent is explicit.

### Production approach

Three combined layers:

1. **Detection / moderation.** Run every inbound message through a classifier
   before processing. Recommended: OpenAI **Moderation API**
   (`omni-moderation-latest`), which returns category flags (`harassment`,
   `hate`, `violence`, `self-harm`, etc.). A cheap keyword list can act as a
   first-pass filter to avoid an extra API call on obvious cases.
2. **De-escalation tone.** The bot must never mirror aggression. On detected
   toxicity it acknowledges the frustration ("entiendo que esto es frustrante"),
   stays calm, and redirects to solving the problem. This is partially covered
   today by the "empatica" instruction in the system prompt.
3. **Escalation / cut-off policy.**
   - Isolated profanity: ignore the tone, keep helping.
   - Repeated abuse or threats: escalate to a human and/or end the session.
   - Always **log** the incident (flagged category, session_id, timestamp) for
     later review.
   - Combine with **rate limiting** per `session_id`/IP to prevent flooding or
     resource-exhaustion ("explotar el bot").

## Consequences

- Positive: the abuse problem is explicitly designed for; the MVP stays simple
  while the production path is clear and standard.
- Negative: the MVP has no real toxicity detection — abusive input that does not
  contain escalation keywords is handled only by the model's tone.
- Where it plugs in: a moderation step would live right after `Prepare Input`
  in the n8n workflow (or as a dependency in the FastAPI layer), setting an
  `abusive` flag that drives the de-escalation/escalation branches.
