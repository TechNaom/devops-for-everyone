# Schema Worksheet: Instrumenting answer-svc

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `schema-solution.md` once you've made a genuine attempt.

## Part 1 — Structured logging schema

For each event `answer-svc` should log, list the fields it should carry
and justify why each field earns its place. You may add rows for events
not listed here if your design calls for them.

| Event | Fields (comma-separated) | Why these fields |
|---|---|---|
| `request_received` | ___FILL_ME___ | ___FILL_ME___ |
| `cache_check_complete` | ___FILL_ME___ | ___FILL_ME___ |
| `db_lookup_complete` | ___FILL_ME___ | ___FILL_ME___ |
| `llm_call_complete` | ___FILL_ME___ | ___FILL_ME___ |
| `request_complete` | ___FILL_ME___ | ___FILL_ME___ |

Answer directly, in a sentence or two each:

1. Which single field must appear on **every** row above, with no
   exceptions? Why does even one call site skipping it undermine the
   whole schema, per the postmortem?
2. The current unstructured logs sometimes include `user_id` and
   sometimes don't, depending on which engineer wrote that call site.
   Should `user_id` be on every event, only some, or none? Justify using
   what you'd actually want to ask during an incident like this one (e.g.,
   "is this failure specific to one user or account, or affecting
   everyone").
3. Should `llm_call_complete` log the actual prompt text and the model's
   full response text? Weigh what that would have helped diagnose in this
   specific incident against what it costs (storage volume at `answer-svc`'s
   traffic, and the fact that prompts/responses may contain user data).

## Part 2 — Golden-signal dashboard

Define what `answer-svc`'s dashboard should actually show. Be specific
enough that a different engineer could build the exact same panels from
your answer alone — "track latency" is not specific enough.

| Signal | What exactly to measure | Broken down by | Alert condition (if any) |
|---|---|---|---|
| Latency | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Traffic | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Errors | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Saturation | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

Answer directly:

1. The postmortem notes that `answer-svc`'s existing error-rate metric is
   tracked **per-service**, not broken down by operation — which is
   exactly why the on-call engineer's first guess (a database issue) was
   wrong and cost time to rule out. What specifically would you change
   about how errors are measured so that "it's the LLM call, not the
   database" would have been visible within the first two minutes,
   without reading a single log line?
2. What should `answer-svc` use as its saturation signal, given it makes
   outbound calls to an LLM provider rather than doing CPU-heavy work
   itself? (Consider: is "CPU usage" actually the right proxy for this
   service, or is there a more specific number — something about
   in-flight LLM calls or a connection/concurrency limit — that would warn
   you before a provider-side slowdown turns into a wall of timeouts?)

## Part 3 — What NOT to instrument

List at least three things you are **deliberately** choosing not to give
their own span, their own log field, or their own dashboard panel, and
justify each using the real overhead trade-off from Sub-topic 3 — not
"it didn't occur to me," but "I considered it and it's not worth the
cost."

| Deliberately not instrumented | Why not, specifically |
|---|---|
| ___FILL_ME___ | ___FILL_ME___ |
| ___FILL_ME___ | ___FILL_ME___ |
| ___FILL_ME___ | ___FILL_ME___ |

Answer directly, in a few sentences:

1. Where's the actual line, for `answer-svc` specifically, between "this
   operation deserves its own span" and "this is internal enough that a
   parent span's self time already covers it well enough"? Use the
   cache check, database lookup, and LLM call as your three reference
   points — are all three worth their own span, or does one of them not
   clearly earn it?
2. If a teammate proposed logging every single retry attempt against the
   LLM provider as its own separate event (not just the final
   success/failure), would you keep that in your design or leave it out?
   Justify using both this incident (there were two retries per failed
   request) and the overhead argument.
