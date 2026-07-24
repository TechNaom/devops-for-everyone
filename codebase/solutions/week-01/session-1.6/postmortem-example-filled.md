# Postmortem: Checkout service returned 500s for 14 minutes after a downstream timeout gap

**Incident date:** 2026-06-11
**Postmortem author(s):** on-call engineer + checkout squad lead
**Severity:** SEV-2 (customer-facing, partial — checkout only, no data loss)
**Status:** Final

---

## 1. Summary (one paragraph, for someone who will never read past this section)

For 14 minutes, roughly 30% of checkout attempts failed with a generic 500 error because the
checkout service's call to the inventory-reservation service had no timeout configured, so a
slow-responding inventory instance caused checkout request threads to pile up and exhaust the
service's connection pool. Mitigated by restarting the affected checkout instances; fully
resolved by adding an explicit 2-second timeout and a circuit breaker around the
inventory-reservation call. No customer data was lost; affected customers who retried
succeeded on the second attempt in the large majority of cases.

## 2. Immediate trigger (what technically happened)

One inventory-reservation service instance began responding slowly (p99 latency rose from
~80ms to over 12 seconds) after a database connection pool on its side became saturated
during an unrelated batch job. The checkout service's HTTP client to inventory-reservation had
no timeout set, so checkout request-handling threads calling that instance blocked
indefinitely instead of failing fast. As more checkout requests arrived, more threads blocked,
until checkout's own connection pool was exhausted and it began returning 500s to all
callers, not just the ones routed to the slow instance.

## 3. Timeline of detection and response

*(times illustrative, UTC)*

| Time (UTC) | Event |
|---|---|
| 14:02 | Inventory-reservation instance's DB pool saturates from a scheduled batch job; its response latency starts climbing |
| 14:06 | Checkout service's connection pool begins exhausting; 500 rate on checkout starts rising, but no alert exists tied to this specific symptom |
| 14:11 | On-call engineer paged by a generic "elevated 5xx" dashboard alert (not a targeted SLO alert — this is itself a Feedback gap, see below) |
| 14:16 | Root cause identified as thread pileup on the inventory-reservation call; affected checkout instances restarted as mitigation |
| 14:16 | Customer impact ends (restart clears the blocked-thread backlog) |
| 15:40 | Explicit timeout + circuit breaker deployed to checkout's inventory-reservation client; incident fully resolved |

## 4. Systemic analysis — Flow

> Flow asks: was any team or stage optimizing itself in a way that ignored its effect on the
> whole system, or was there an unowned handoff between stages?

The checkout team and the inventory team each owned their own service's reliability in
isolation; neither team had an explicit, shared review step for cross-service call
configuration (timeouts, retries, circuit breakers) when checkout originally integrated with
inventory-reservation eight months ago. The missing timeout wasn't anyone's assigned
responsibility to catch — it fell into a gap between "checkout's code review" (which didn't
flag it, since a missing timeout doesn't fail a unit test) and "inventory's reliability
review" (which reasonably only covers inventory's own service, not its callers' client
configuration).

## 5. Systemic analysis — Feedback

> Feedback asks: how quickly, and from how close to the actual cause, did the first real
> signal of a problem arrive? What signal *could* have existed earlier — a required CI check,
> a canary, a monitoring alert tied to a real SLO — but didn't?

The actual detection signal was a generic "elevated 5xx rate" dashboard alert, five minutes
after customer impact began — not a signal close to the actual cause (thread pool
exhaustion, or downstream latency). A latency-based alert on the inventory-reservation client
specifically (e.g., "p99 call latency to inventory-reservation exceeds 500ms for 2 minutes")
would have fired at roughly 14:04, seven minutes earlier than the generic alert did, and would
have pointed directly at the actual mechanism rather than a symptom.

## 6. Systemic analysis — Continual Learning

> Continual Learning asks: has this organization seen a version of this failure before, and
> if so, what did it actually learn from it last time? What would need to be true of this
> process for the *next* team to benefit from what this incident teaches?

A very similar incident happened four months ago between the pricing service and a different
downstream dependency, also caused by a missing timeout; that postmortem's action item was
"pricing team, add a timeout to that specific call," which was completed, but the underlying
pattern (missing timeouts on cross-service HTTP clients being unenforced, undetected, and
retaught team-by-team) was never addressed at the platform level. This incident is that same
systemic gap resurfacing in a different service, which means the previous fix was scoped too
narrowly to actually prevent a recurrence.

## 7. Concrete follow-up items

| # | Action | Owner | Due | Status |
|---|---|---|---|---|
| 1 | Add an explicit timeout + circuit breaker to checkout's inventory-reservation client | Checkout squad | 2026-06-11 | Done (deployed same day, see timeline) |
| 2 | Add a lint/static-analysis rule to the platform's shared HTTP-client library that fails CI if a client is constructed with no explicit timeout configured | Platform engineering | 2026-06-25 | Not started |
| 3 | Add a latency-based alert (p99 over 500ms for 2 min) on every registered cross-service call in the service catalog, not just checkout's | SRE team | 2026-07-02 | Not started |

## 8. One-sentence summary for leadership

The platform currently has no systemic enforcement against missing timeouts on cross-service
calls, which has now caused two similar customer-facing incidents in four months across two
different teams — the fix this time is a platform-level CI rule and alerting standard, not
another single-service patch.
