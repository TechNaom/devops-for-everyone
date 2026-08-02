# Session 10.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Availability and quality are genuinely different SLIs, measuring genuinely different failure
modes — a request can complete without erroring (availability's concern) and still return a wrong,
unsupported, or hallucinated answer (quality's concern). This dataset is built specifically to show
both at once: `100%` availability against a `99%` target, alongside a quality SLI that's burned
`600%` of its error budget. A is the "done technically" trap this whole session is built around —
treating availability as the only signal that matters is exactly the blind spot 10.4 argues an AI
service can't afford. C is wrong: a response can fail the quality check while still returning
normally (no exception, no timeout) — conflating the two fields would make it impossible to ever
represent "technically fine, substantively wrong." D is a distractor — both SLIs are computed from
the exact same request log, just against different fields (`success` vs. `quality_ok`) on each
record.

---

**2. Grading guidance — look for:**

- The core point: a fast failure (fails immediately, cheaply) and a slow failure (times out after
  real, wasted work) are different problems with different causes and different fixes — blending
  them into one average erases that distinction the same way 10.2 argued for a generic service.
- The edge case: this session's own `service_request_log.json` has zero requests with
  `success: false`, so `latency_failed_avg_ms` has to return `None` rather than raising a
  `ZeroDivisionError` or silently defaulting to `0`. A strong answer explicitly notes that `0`
  would be actively misleading here — it would read as "failures resolve instantly," when the true
  answer is "there's nothing to measure because there were no failures in this batch."
- Full credit requires naming both the design reason (fast vs. slow failure are different signals)
  and the specific zero-failures edge case this dataset actually exercises.

---

**3. Grading guidance — look for:**

- The core point: the blended `70%` number tells an on-call engineer *that* something is wrong
  with quality, but gives them nothing to act on — it doesn't say which model, which traffic
  pattern, or which code path is actually responsible. The per-model breakdown turns "the quality
  SLI is over budget" into "go look at `rag-research-agent` specifically" — an actionable next step
  instead of a vague alarm.
- A strong answer notes the practical risk of relying only on the blended number: an engineer might
  spend time investigating `support-copilot` (which is actually fine at `90%`) or make a
  fleet-wide change that unnecessarily penalizes it, because nothing in the aggregate number pointed
  at the actual source of the problem.
- Full credit requires connecting this back to 10.1's aggregation-hides-detail point by name or by
  clearly describing the same underlying idea: an aggregate number can be healthy-looking or
  alarming without telling you where to look.

---

**4. Answer: B**

`allowed_failures = total_requests * (1 - target)` can land at exactly `0` (a `1.0`, zero-tolerance
target) or very close to it at small sample sizes — this session's own quality SLI computes
`allowed_failures ≈ 1.0` from just 20 requests, which is small enough that a slightly stricter
target could easily push it to `0`. Dividing `actual_failures` by an `allowed_failures` of `0`
without a guard would crash the script outright, exactly when the budget math is most extreme (a
zero-tolerance SLO) and therefore most worth reporting correctly. A, C, and D are all false: this
is an ordinary runtime division-by-zero risk with no relation to Python's syntax rules,
`allowed_failures` absolutely can reach `0` for realistic target/sample combinations, and the guard
has a direct, observable runtime effect (the difference between a correct `0%`/`inf%` report and a
crashed script).

---

**5. Grading guidance — look for:**

- The core point: a version that only computes the availability error budget would report this
  exact dataset as fully healthy — `100%` availability, `0%` of budget consumed, nothing further to
  say — because every request in the batch technically succeeded. That report isn't just
  incomplete, it's actively wrong about the service's real state: `70%` of responses failed the
  quality check, `600%` of the quality budget is consumed, and a platform team relying on the
  availability-only report would have no way to know any of that.
- A strong answer also notes the second omission compounds the first: even a version that *did*
  compute the quality SLI, but skipped `compute_model_breakdown`, would only ever surface a blended
  `70%` quality number — enough to know something's wrong, not enough to know `rag-research-agent`
  specifically is the cause.
- Full credit requires explicitly naming the gap between "runs cleanly and reports a number" and
  "reports the actual state of the system" — the same "done well vs. done technically" distinction
  Session 9.6 built for a gateway router, now applied to an SLO report.

---

**6. Grading guidance**

- **The actual problem:** saturation (queue depth) is supposed to be a *leading* indicator —
  warning you a service is getting overloaded *before* users see failures, the way 10.2 argued.
  Narrowing the average to only successful requests systematically excludes exactly the requests
  most likely to have arrived during a period of high load (a deep queue is often *why* a request
  eventually failed or timed out) — which quietly biases the reported saturation number downward,
  hiding the load spikes that would have been the actual early warning.
- **Why this matters concretely:** in a batch where saturation and failures are correlated (as they
  usually are in a real overloaded service), computing saturation only over the "everything looked
  fine" subset produces a number that looks calmer than reality — defeating the entire point of
  saturation as an early-warning signal.
- **The correct behavior:** saturation should be computed across *all* requests, successful and
  failed alike, precisely because it's meant to describe the service's overall load state at the
  moment each request arrived, not just the load state during requests that happened to succeed.

Full credit requires identifying that saturation's role is specifically to warn *before* failures
happen, and explaining why filtering it down to only-successful requests undermines that leading-
indicator purpose rather than just being a stylistic inconsistency.
