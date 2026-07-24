# Architect-Level Postmortem Worksheet (Multi-Team) — Reference Solution

**Incident:** The Reporting Pipeline Outage

> Reference example — your specific wording should differ. Compare whether
> you identified a comparable per-team breakdown, traced the actual signal
> delay across the full chain (not just the first gap), and proposed fixes
> owned above individual-team level.

---

## 1. Per-team breakdown

### Checkout Team
```
Locally reasonable: adding optional fields to an event schema, as a
follow-up fix from an earlier incident, and confirming their own consumers
still worked. Not visible to them: that any other team's ingestion code
might treat "unknown field" as a rejection condition rather than something
to safely ignore, and that there was no shared process for announcing an
event-schema change to anyone outside their own team.
```

### Data Platform Team
```
Locally reasonable: using a strict schema validator that rejects unknown
fields, a conservative choice made years ago specifically to catch bad data
early. Not visible to them: that this validator's conservatism, without an
alert on rejection volume, would silently and invisibly start dropping a
meaningful fraction of real, valid events the moment any upstream producer
evolved its schema without their knowledge.
```

### Inventory Service Team
```
Not directly implicated in this specific incident's root cause, but shares
the same systemic condition as Checkout: no process exists for this team to
know whether a schema change on its side would similarly break downstream
ingestion. This team is exposed to the identical risk and would very
plausibly cause the next version of this same incident.
```

### Finance/Reporting Team
```
Locally reasonable: relying on the pipeline's output as their source of
truth, since they have no engineering ownership over it and were told it
was reliable. Not visible to them: any way to independently verify report
accuracy day to day -- they'd previously asked for this and it was
deprioritized, leaving them with no tool other than "does this number feel
approximately right," which is exactly what caused the multi-hour delay
in even recognizing something was wrong.
```

## 2. Flow — where local optimization broke the whole system

```
First: the Checkout Team's schema change was optimized entirely around their
own consumers' correctness, with zero visibility into (or process for
discovering) every other consumer of that event stream -- a classic Flow
violation, where "my part of the pipeline is correct" was treated as
sufficient without anyone owning correctness of the pipeline as a whole.

Second: the Data Platform Team's strict-validator design was optimized for
data quality in isolation (reject anything that doesn't match the known
schema) without being paired with the corresponding Flow-level obligation --
if you're going to silently reject data, you need equally strong Feedback
tied to that rejection, or the "catch bad data early" safeguard actually
becomes an unmonitored silent-data-loss mechanism instead.
```

## 3. Feedback — tracing the actual signal delay

| Detectable since | Actually known by | Gap | What signal was missing |
|---|---|---|---|
| Monday night (validator started rejecting events) | Tuesday, 1:00 p.m. (Finance escalates) | ~15 hours | An alert threshold on the rejected-events counter, which existed but was purely passive |
| Tuesday, 1:00 p.m. (Data Platform starts investigating) | Wednesday, 10:00 a.m. (root cause traced to schema change) | ~21 hours | A schema-change registry or notification log Data Platform could search, instead of manually reconstructing six weeks of history |
| Six weeks ago (schema change shipped) | Wednesday (Checkout/Inventory looped in) | ~6 weeks | Any cross-team notification when a shared event schema changes, rather than discovery only after an incident traces back to it |

## 4. Continual Learning — new risk, or accepted one?

```
This was an accepted, unaddressed risk, not a new discovery -- several
engineers privately knew schema changes weren't formally communicated, and
Finance had previously and explicitly asked for independent report
verification and been deprioritized. That's the clearest possible signal of
a Continual Learning gap that predates this specific incident: the
organization had no mechanism for a known, unpriced risk to surface through
any channel *other than* an actual outage. A healthy Continual Learning
practice would have a route for "everyone knows X is a risk" to become a
tracked, prioritized item long before it causes a cross-team incident --
e.g., a recurring risk-review process, or treating a near-miss/informal
warning as seriously as a formal incident report.
```

## 5. The architect-level fix

1. **A shared, mandatory event-schema registry with change notification** — owned by a Platform/Architecture function above any single producing team, because no individual team (Checkout or Inventory) can be expected to know every downstream consumer of an event stream they publish; the registry has to be a shared, org-level contract, not something each team maintains bilaterally with whoever it currently knows about.
2. **Alerting thresholds required on any "silent rejection" mechanism, enforced as a platform standard** — owned by the Data Platform Team's leadership together with whatever central observability/SRE function exists, because "we have a counter but nobody watches it" is a pattern that will recur anywhere a passive metric exists without an ownership requirement attached to it.
3. **A lightweight, independent data-quality check available to non-engineering consumers like Finance** — owned by the Data Platform Team as a first-class deliverable of the pipeline (not a nice-to-have), because Finance has no code in this system and cannot be expected to build their own verification tooling; if verification only exists inside engineering, a whole class of downstream consumers will keep discovering problems the slow, informal way this incident shows.
4. **A recurring, org-level "known risk" review** (e.g., quarterly) where informally known risks like "schema changes aren't tracked" get formally logged and prioritized — owned by engineering leadership across the affected teams jointly, because this specific risk was known privately for an unknown period of time with no mechanism to force it into a prioritization conversation before it caused real damage.

## 6. One-paragraph executive summary

```
This incident was not caused by any single team's mistake -- it was caused
by the absence of a shared contract for how event schemas change and get
communicated across team boundaries, combined with a silent data-rejection
safeguard that had no alerting attached to it. Both gaps were privately
known risks before this incident, with no process for a known-but-unpriced
risk to get organizational attention before it caused a 24+ hour, multi-team
outage in financial reporting. The fix is a shared schema registry with
mandatory change notification, a platform-wide alerting standard for any
silent-rejection mechanism, and an independent data-quality check available
to non-engineering consumers like Finance -- three investments owned above
any single team, because no team involved in this incident could have
prevented it acting alone.
```
