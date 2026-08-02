# Postmortem: answer-svc Elevated Error Rate, 2026-07-14

**Status:** Resolved. **Severity:** SEV-2. **Duration of investigation:** 45 minutes (14:22 UTC page received &mdash; 15:07 UTC root cause identified).

## Summary

`answer-svc`'s error-rate dashboard paged on-call at 14:22 UTC, showing
error rate climbing from a baseline of ~0.3% to 4.1% starting around
14:10 UTC. The dashboard's latency and traffic panels looked otherwise
normal &mdash; no traffic spike, no broad latency degradation, just an
isolated rise in the error-rate line. Root cause was eventually identified
as intermittent timeouts against the LLM provider's API during a partial
outage on their end, resolved by 15:10 UTC when the provider's status page
confirmed recovery.

## What the dashboards told us (and didn't)

The error-rate panel did exactly its job: it fired, it was accurate, and
it gave a precise time window (starting ~14:10 UTC). What it could not
tell us was *why* requests were failing, or whether every failure shared
the same cause. The on-call engineer's working hypothesis at 14:25 was a
downstream database issue, based on nothing more than "database problems
are the most common cause of past incidents" &mdash; there was no signal
in the metrics pointing specifically at the LLM call versus the database
versus anything else, because latency and error-rate metrics were tracked
per-service, not broken out per external call.

## What actually took 45 minutes

`answer-svc`'s logs are unstructured free text (see
`unstructured-logs-sample.txt` for a representative excerpt). No log line
anywhere in the service carries a request ID or any other field that
identifies which request it belongs to. Diagnosing this incident required:

1. Grepping the log stream for `ERROR` in the 14:10&ndash;14:22 window,
   which returned several hundred matching lines across roughly four
   million total log lines produced in that window.
2. For each `ERROR: llm call failed: upstream timeout` line, manually
   inspecting the handful of lines immediately before and after it in the
   raw file, and *assuming* — with no way to actually verify it — that
   adjacent lines belonged to the same request. Under concurrent traffic,
   this assumption is frequently wrong: two unrelated requests' log lines
   can interleave in the file in almost any order.
3. Once enough of these manually-reconstructed request "stories" were
   collected, a pattern emerged: every visible failure was an LLM call
   timing out, not a database issue. Nothing about the log format made
   this obvious quickly — it took eyeballing roughly thirty separate error
   occurrences before the engineer was confident enough in the pattern to
   check the LLM provider's status page, which is what actually confirmed
   the root cause at 15:07.

Total time from page to root cause: 45 minutes. An estimated 30&ndash;35
of those minutes were spent specifically on step 2 &mdash; manually
reconstructing which log lines belonged to the same request, with no
reliable way to be certain the reconstruction was even correct.

## Contributing factors

- **No request ID (or any correlating field) on any log line.** This is
  the single largest contributor to the 45-minute investigation time.
  With a request ID, every one of the ~30 error occurrences could have
  been isolated and read as a complete story in seconds, not reconstructed
  by hand from adjacent, unlabeled lines.
- **No per-operation instrumentation.** `answer-svc`'s metrics tracked
  request latency and error rate as one number per request, with no
  breakdown by which sub-operation (cache check, database lookup, LLM
  call) was actually involved. A metric showing "LLM call error rate"
  specifically, separate from the overall request error rate, would have
  pointed directly at the LLM provider within the first few minutes,
  without needing to read a single raw log line.
- **Inconsistent log fields across call sites.** Some log lines include a
  `user_id`; most don't, apparently depending on which engineer wrote that
  particular call site. There's no consistent schema at all — every
  message is a hand-written sentence.

## Follow-up action (this is the task)

`answer-svc` needs a real structured-logging schema and a golden-signal
dashboard that would have turned this 45-minute investigation into
something closer to 5. That design work is this project.
