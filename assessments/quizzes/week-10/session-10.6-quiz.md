# Session 10.6 Quiz: Week 10 Lab — Mini Build Day

Six questions, mixed format, drawing across all five of this week's topics. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** `service_request_log.json` shows a service with a `0.0%` error rate — every
request technically succeeded. Its `quality_ok` rate is only `70%`, well below the SLO's
`quality_target` of `95%`. What's the correct interpretation?

A. The service is healthy — a `0%` error rate is the only signal that actually matters for SRE purposes
B. The service is burning through its quality error budget despite looking perfectly healthy on the traditional availability SLI — the two SLIs are measuring genuinely different things
C. The quality SLI is redundant with the availability SLI, since a `quality_ok: false` response should have also been logged as `success: false`
D. There isn't enough information to say anything, since availability and quality can't both be evaluated against the same request log

---

**2. (Short answer)** `compute_golden_signals` tracks `latency_success_avg_ms` and
`latency_failed_avg_ms` as two separate fields, rather than one blended `latency_avg_ms` across all
requests. Explain the design judgment behind that split, and what specific edge case a correct
implementation has to handle when a batch (like this session's own data) happens to have zero
failed requests.

---

**3. (Scenario)** `compute_model_breakdown` computes `quality_ok_rate` separately for
`support-copilot` (`90%`) and `rag-research-agent` (`50%`), rather than one blended `70%` figure
across the whole fleet. Explain why the per-model breakdown matters here specifically — what would
an on-call engineer be unable to do with only the blended `70%` number that the per-model
breakdown makes possible?

---

**4. (Multiple choice)** `compute_error_budget` computes `allowed_failures` as
`total_requests * (1 - target)`. For this session's 20-request batch and a `quality_target` of
`0.95`, `allowed_failures` comes out to `1.0`. Why does the function need to guard against
`allowed_failures` being `0` (or very close to it) rather than dividing by it directly?

A. Python raises a syntax error when dividing by a variable that could be zero
B. A target of `1.0` (zero tolerance) or a small enough sample makes `allowed_failures` exactly `0` — dividing `actual_failures` by `0` would crash the script instead of correctly reporting `0%` consumed (no failures) or an unbounded overage (any failures at all)
C. It doesn't matter — `allowed_failures` can never actually reach `0` in practice
D. The guard exists only to satisfy a linter, with no real runtime consequence

---

**5. (Short answer)** A "done technically" version of this session's build might implement
`compute_error_budget` only for the availability SLI, skip `compute_model_breakdown` entirely, and
still run cleanly against `service_request_log.json`. Using this session's "done well vs. done
technically" framing, explain what such a version would report about this specific dataset, and why
that report would be actively misleading to a platform team relying on it — not just incomplete.

---

**6. (Scenario)** A teammate's implementation of `compute_golden_signals` computes
`saturation_avg_queue_depth` by averaging `queue_depth_at_arrival` only across *successful*
requests, the same subset used for `latency_success_avg_ms`. What's the actual problem with
narrowing the saturation calculation to that same subset, tying your answer back to what
saturation is supposed to warn you about in the first place?

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-10/session-10.6-quiz-answers.md`](../../answer-keys/week-10/session-10.6-quiz-answers.md)*
