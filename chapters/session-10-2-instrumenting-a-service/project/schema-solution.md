# Schema Solution: Instrumenting answer-svc

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific field names; what should match is the
*shape* of the reasoning: a request ID on every single line with no
exceptions, errors and latency broken down by operation (not just by
service), a saturation signal that actually fits what this service does,
and a deliberate, justified list of what's left out.

## Part 1 — Structured logging schema

| Event | Fields | Why these fields |
|---|---|---|
| `request_received` | `request_id`, `timestamp`, `event`, `user_id` | The entry point of the trail — every other event for this request inherits `request_id` from here. `user_id` is included from the start so a later "is this affecting one account or everyone" question doesn't require re-deriving it from a downstream event. |
| `cache_check_complete` | `request_id`, `timestamp`, `event`, `duration_ms`, `cache_hit` (bool) | Fast operation, rarely fails — `success` isn't very informative here since a cache check essentially always "succeeds" in the sense of not erroring; `cache_hit` is the field that actually carries information (whether a downstream lookup is about to be needed). |
| `db_lookup_complete` | `request_id`, `timestamp`, `event`, `duration_ms`, `success`, `error_reason` (if failed) | Standard operation-level fields, matching the exercise's shape. `error_reason` specifically (not just `success: false`) is what would let a future incident distinguish "database timed out" from "record not found" from "connection pool exhausted" without needing a stack-trace-level log line. |
| `llm_call_complete` | `request_id`, `timestamp`, `event`, `duration_ms`, `success`, `error_reason` (if failed), `tokens_in`, `tokens_out`, `estimated_cost_usd`, `model_name` | Everything a normal external call needs, plus the AI-specific fields Sub-topic 4 argues for. `model_name` is added here specifically because `answer-svc` may call more than one model over time (a fallback model, an A/B test) — without it, cost and latency data can't later be broken down by which model actually produced it. `error_reason` here is what would have let this incident's actual failure (`upstream_timeout`) show up as a structured, filterable value instead of a free-text sentence. |
| `request_complete` | `request_id`, `timestamp`, `event`, `success`, `total_duration_ms`, `queue_depth_at_request` | The summary line — everything needed to reconstruct the request's overall outcome without re-reading every operation line, plus the saturation proxy captured at the moment this specific request arrived. |

1. **`request_id`, on every single line, with zero exceptions.** The
   postmortem's single largest contributing factor was that not one log
   line anywhere in the current system carries anything identifying which
   request it belongs to. Even one call site that forgets to include it
   reintroduces exactly the "guess from adjacent lines" problem the whole
   redesign exists to eliminate — a schema that's 95% consistent is not
   meaningfully better than one that's 0% consistent, because the
   engineer investigating an incident can't know in advance which lines
   are the missing 5%.
2. **`user_id` belongs on `request_received` only, not repeated on every
   downstream event.** It's genuinely useful during an incident — "is
   this happening to one account or everyone" is a real, common
   diagnostic question — but it doesn't need to be duplicated on every
   single operation line once `request_id` already ties everything
   together; a query tool can always join `request_id` back to the
   `request_received` line to recover `user_id` when needed, which avoids
   repeating the same field five times per request for no added value.
3. **No — do not log full prompt or response text on `llm_call_complete`
   by default.** It's tempting, because in *this specific* incident the
   content of the prompts and responses wasn't actually the problem (the
   calls were timing out, not returning bad content), so full text
   logging wouldn't have shortened this particular investigation at all.
   Meanwhile the cost is real and ongoing: prompt/response text is
   frequently the largest single field on the line, multiplies storage
   cost significantly at `answer-svc`'s traffic volume, and may contain
   user-submitted data that shouldn't be sitting in a general-purpose log
   store indefinitely. A better middle ground: log the token counts and a
   content hash (enough to detect "was this the exact same prompt as
   another failing request," without storing the text itself), and reserve
   full prompt/response capture for an explicit, short-retention debug
   flag that can be turned on for a specific investigation — not logged
   unconditionally on every request by default.

## Part 2 — Golden-signal dashboard

| Signal | What to measure | Broken down by | Alert |
|---|---|---|---|
| Latency | `total_duration_ms` (p50/p95/p99), **plus** `llm_call` duration specifically as its own panel | success vs. failure (two separate lines/panels, never blended), and LLM call latency separately from overall request latency | Page if failed-request p95 latency crosses a threshold *and* the failure rate is climbing — a slow failure spike is a different, often more urgent signal than a fast one |
| Traffic | Requests per minute | Overall, and the fraction of requests that trigger an `llm_call` at all (vs. served entirely from cache/db) | No page — traffic on its own isn't an incident signal, but it's the denominator every other panel needs |
| Errors | Error rate (%) | **By operation** — `cache_check` error rate, `db_lookup` error rate, `llm_call` error rate, each as its own line, not just one blended "request error rate" | Page if `llm_call` error rate specifically exceeds ~2% over a 5-minute window — a threshold tuned to this operation, not shared with the much-lower-baseline database error rate |
| Saturation | Concurrent in-flight `llm_call`s (a proxy for how close `answer-svc` is to whatever concurrency limit or connection pool cap it has against the LLM provider) | N/A — one number for the service | Page if in-flight LLM calls sit near the configured concurrency ceiling for a sustained period — the leading indicator that the *next* burst of traffic will start timing out |

1. **Break error rate down by operation, not just by service.** The
   postmortem's second-largest contributing factor was that "error rate"
   was one blended number — so an engineer investigating had no signal
   pointing at the LLM call specifically, and defaulted to guessing based
   on which cause was historically most common. A per-operation error-rate
   panel (`llm_call` error rate as its own line) would have shown a spike
   isolated to exactly one operation within the first data point after
   14:10 — that's the two-minutes-not-forty-five-minutes difference this
   project is actually about.
2. **CPU usage is the wrong saturation proxy for `answer-svc`.** This
   service spends most of its time waiting on an outbound network call
   (the LLM provider), not doing CPU-bound work — a CPU graph would stay
   flat and unremarkable through an incident exactly like this one, which
   was entirely about the provider slowing down, not about `answer-svc`
   running out of its own compute. The more specific, more useful number
   is **concurrent in-flight LLM calls** relative to whatever concurrency
   limit or connection pool cap the service enforces against the
   provider — climbing toward that ceiling is the leading indicator that
   requests are about to start queuing and timing out, which is precisely
   what this incident's failures looked like from the outside.

## Part 3 — What NOT to instrument

| Deliberately not instrumented | Why not |
|---|---|
| A separate span for cache-key construction / hashing inside `cache_check` | Sub-millisecond, in-memory, deterministic — its duration is never going to be the answer to "why was this request slow," and `cache_check`'s own span already covers it via self time. A dedicated span here is pure overhead with no diagnostic upside. |
| Full LLM prompt/response text on every request by default | Covered in Part 1 — real storage and data-sensitivity cost, with no benefit to this specific incident type; reserved for an explicit, short-retention debug flag instead. |
| A separate logged event for every individual retry attempt against the LLM provider | See below — kept as a *field*, not a separate *event*. |

1. **The line, for `answer-svc` specifically: cache check and database
   lookup get exactly one span/log line each (their existing
   `cache_check_complete` / `db_lookup_complete` events, nothing finer);
   the LLM call is the one operation that could arguably justify going
   further** (e.g., splitting "time to first token" from "total
   generation time" for streaming responses), because its latency is both
   the largest single contributor to request time and the one most worth
   understanding in more detail. Cache checks and database lookups are
   fast, predictable, internal-boundary operations where one span per
   operation is already enough — going finer (e.g., separately timing the
   SQL parse vs. execution inside `db_lookup`) would be exactly the kind
   of instrumentation Sub-topic 3 warns against: technically possible,
   real cost, and not something that would change what an on-call
   engineer does next for this service.
2. **Keep retry attempts, but as a `retry_count` field on the final
   `llm_call_complete` line, not as a separate logged event per
   attempt.** This incident specifically involved two retries per failed
   request — that's genuinely useful to know (it tells you the failure
   wasn't a single blip, and it's relevant to understanding total latency
   and cost, since a retried call may be billed for each attempt). But
   logging each retry as its own fully separate structured event triples
   the log volume for every failing request without adding information
   a `retry_count` field on the final line doesn't already capture just
   as usefully — the overhead isn't justified by the marginal diagnostic
   value once the count itself is recorded.
