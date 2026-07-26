# Session 3.1 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

CI is a discipline — small, frequent merges to a shared trunk, with automated verification that's actually trusted and actually enforced — not a specific tool or the mere presence of a pipeline. This team owns real CI tooling but is practicing something closer to the opposite of CI: long-lived branches (rare, enormous integrations) and a pipeline whose red result doesn't block anything. If a learner picks A or C, it's worth checking whether they're equating "we have a CI tool configured" with "we practice CI" — that's exactly the misconception this session exists to correct.

---

**2. Grading guidance — look for these three, correctly ordered and distinguished:**

- **Unit tests** (most numerous, fastest): test one function or class in isolation, with dependencies faked or mocked out — fast, cheap, and precisely diagnosable when they fail.
- **Integration tests** (fewer, slower): test how two or more real components work together (e.g., real database calls, real inter-module calls) rather than whether any single function's internal logic is correct.
- **End-to-end (E2E) tests** (fewest, slowest): test the whole system as a user would experience it — the most realistic, but also the most brittle and the most expensive to run and maintain.

Full credit requires all three named in the correct order with a roughly correct one-sentence distinction for each. Partial credit if the names are right but a learner conflates integration and E2E (a common mix-up worth flagging — integration tests real components collaborating, generally within your own system; E2E tests the whole system end to end, generally including the UI/API surface a real user would hit).

---

**3. Grading guidance**

This is an **inverted pyramid** — most of the coverage sits in the slowest, most brittle tier (E2E), with very little coverage in the fast, cheap, reliable tier (unit tests). A strong answer explains the behavioral mechanism: because roughly one in six runs fails for reasons unrelated to any real bug (flakiness, timing, shared staging state), engineers learn through repeated experience that a red build often doesn't mean anything is actually broken. The predictable response is to start re-running failed builds "just in case" or merging on red entirely — at which point the pipeline has stopped functioning as verification, even though it's still technically running on every commit. Partial credit if the answer names "inverted pyramid" correctly but doesn't connect it to the specific behavioral erosion of trust in the pipeline's signal.

---

**4. Answer: B**

A CI pipeline's actual product is the speed and reliability of the signal it gives a developer about whether their change is safe — not merely that tests were run, and not the raw count of tests. A. is the classic trap: technically true (tests did run) but misses that a slow, untrustworthy signal fails to deliver the thing CI is actually for. If a learner picks A, check whether they're thinking of CI as a checkbox/compliance activity rather than a feedback mechanism.

---

**5. Grading guidance**

A strong answer names the mechanism directly: if merging a change means committing to a long, possibly unreliable wait, the rational individual response is to batch more work into each merge, so that tax is paid less often — which produces exactly the large, infrequent, high-risk integration pattern CI was invented to prevent. This connects back to Session 1.1's Second Way (Feedback: catching problems as close as possible, in time and information, to their source) — slow feedback doesn't just cost minutes, it actively erodes the small-batch discipline that makes fast, reliable feedback possible in the first place, creating a feedback loop in the wrong direction. Partial credit if the answer identifies that slow CI encourages bigger merges but doesn't explicitly connect this back to why it undermines CI's own purpose.

---

**6. Grading guidance**

The current ordering runs the most expensive check (25-minute E2E suite) *first*, meaning a commit with an obvious syntax error — something a lint/type-check step would catch in seconds — still burns the full 25 minutes of E2E runtime (and likely fails there anyway, or worse, produces a confusing unrelated-looking failure) before the pipeline ever reaches the check that would have caught it instantly. This wastes both developer time (the syntax error isn't reported for ~27 minutes instead of ~8 seconds) and CI compute (an expensive stage ran against a build that was already guaranteed broken).

A strong answer proposes reordering to run **cheapest and fastest first, halting on first failure**: lint/type-check (seconds) → unit tests (tens of seconds to minutes) → integration tests (minutes) → E2E tests (minutes to tens of minutes) last. This way, a broken build fails in seconds when the bug is that cheap to catch, and expensive stages only run against builds that have already passed every cheaper check — which is both faster for the developer and cheaper in CI compute.
