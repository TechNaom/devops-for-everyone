# Session 8.1 Quiz: CD vs. CI

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-8.1-quiz-answers.md`](../../answer-keys/week-08/session-8.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What does a green CI pipeline actually guarantee?

A. That the change is safe to release to production right now
B. That the change, combined with everything else on the branch, passed the checks that were run against it, and produced a versioned artifact
C. That a human has reviewed and approved the release
D. That the deployed version matches what's declared in the deployment configuration

---

**Q2. (Short answer)** Define an artifact, and explain why CD's ability to reason about "what should be running" depends on CI producing one.

---

**Q3. (Fill in the blank)** Continuous __________ automatically prepares every passing change for release but leaves the final production release decision to a human; Continuous __________ releases every passing change automatically, with no human gate at all.

---

**Q4. (Multiple choice)** What is the main practical cost of bundling CI and CD into one undifferentiated pipeline (build, test, and deploy all in the same run with no gate)?

A. It makes the pipeline run slower overall
B. It loses independent rollback, a place to insert non-test gates, and a clear intentional answer to "what's running right now"
C. It's impossible to use containers with a bundled pipeline
D. Nothing — a single pipeline is strictly simpler and has no real downside

---

**Q5. (Scenario)** A team's pipeline runs unit tests, then immediately runs `kubectl apply` against production the moment tests pass — no staging, no approval step. A Friday-afternoon dependency-bump commit sails through CI (existing tests don't exercise the database migration it triggers) and is live in production minutes later, causing an outage discovered hours after everyone's gone home. Explain what specifically went wrong here in terms of CI vs. CD, and what the pipeline was missing.

---

**Q6. (Short answer)** Explain why "the tests passed" and "this model is safe to serve" are further apart than for typical application code, and what kind of gate a model-delivery pipeline needs that an ordinary CI pass/fail check cannot provide.
