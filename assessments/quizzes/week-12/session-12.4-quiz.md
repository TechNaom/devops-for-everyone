# Session 12.4 Quiz: Evaluation Pipelines as Infrastructure

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.4-quiz-answers.md`](../../answer-keys/week-12/session-12.4-quiz-answers.md).

---

**Q1. (Multiple choice)** What does "eval as infrastructure" mean, as distinct from "eval as a notebook someone runs by hand"?

A. It means the eval suite uses a bigger, more expensive judge model
B. It means the eval runs automatically on every candidate, produces reproducible results from a pinned scoring method, and treats the golden set and thresholds as versioned artifacts — not properties of a person remembering to run it correctly
C. It means the eval only needs to run once, at the very start of a product's lifetime
D. It means a human no longer needs to be involved in evaluation at all

---

**Q2. (Short answer)** Explain how an eval suite can produce a completely honest, accurate "pass" result and still fail to catch a real regression. Use the distinction between a scoring error and a coverage gap.

---

**Q3. (Fill in the blank)** `north-relay`'s golden set had __________ examples and was __________ days old at the time of the incident; the long-form sequence feature that regressed had shipped __________ days (11 weeks) earlier with zero golden-set coverage.

---

**Q4. (Multiple choice)** Why does a golden-set freshness policy need both an age-based trigger and a coverage-based trigger, rather than just checking golden-set age?

A. Age and coverage are actually the same check, so this is a trick question
B. A golden set can be perfectly fresh in age terms (recently updated) while still having zero examples for a feature that shipped after that update — coverage gaps aren't caught by an age check alone, which is exactly what happened to `north-relay`
C. Coverage checks are easier to compute than age checks, so they should replace them
D. Age-based checks are unnecessary once a product stops shipping new features

---

**Q5. (Scenario)** A teammate proposes that human-in-the-loop review should fully replace automated eval scoring, arguing "a person reading the output will always catch more than a metric will." Using this session's argument about what each approach is and isn't good at, explain what's wrong with that proposal and what the right relationship between the two actually is.

---

**Q6. (Short answer)** Explain the parallel between this session's golden-set-staleness argument and Session 11.6's unattributed-spend argument — what's the shared structural mistake, and what's the shared fix?
