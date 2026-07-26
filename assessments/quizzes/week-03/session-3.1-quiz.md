# Session 3.1 Quiz: What CI Actually Buys You

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A team owns a fully configured GitHub Actions pipeline that runs on every pull request. Developers, however, work on feature branches for two to three weeks before merging, and the pipeline's result doesn't block merging when it's red. Is this team practicing Continuous Integration?

A. Yes — they have automated tooling running on every PR, which is what CI means
B. No — CI is a discipline of frequent, small, trunk-bound merges with automated verification that's actually enforced; owning the tooling isn't the same as practicing the discipline
C. Yes, as long as the pipeline eventually turns green before release
D. No, because GitHub Actions specifically isn't considered a "real" CI tool

---

**2. (Short answer)** Name the three layers of the testing pyramid in order from most numerous/fastest to least numerous/slowest, and describe in one sentence each what distinguishes what each layer actually tests.

---

**3. (Scenario)** A team's automated test suite is almost entirely browser-driven end-to-end tests, with only a handful of true unit tests for the underlying business logic. The suite takes 30+ minutes to run and fails for unrelated, flaky reasons roughly one run in six. Explain what this team's pyramid shape is called, and describe the specific behavioral change this is likely to produce in how engineers treat a red build over time.

---

**4. (Multiple choice)** Which statement most accurately describes what a CI pipeline's "product" actually is?

A. A record that tests were executed, regardless of how long it took
B. The speed and reliability with which a developer learns whether their change is safe
C. A compliance artifact required for audits
D. The number of tests in the suite

---

**5. (Short answer)** Explain the mechanism by which slow, unreliable CI feedback pushes developers toward larger, less frequent merges — connect your answer explicitly to why this undoes the point of practicing CI in the first place.

---

**6. (Scenario)** A pipeline currently runs, in this fixed order regardless of outcome: a 25-minute end-to-end test suite, then a 2-minute unit test suite, then an 8-second lint/type-check step. A developer pushes a commit with an obvious syntax error. Explain what's wrong with this ordering using the idea of fail-fast design, and describe the ordering you'd use instead and why.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-03/session-3.1-quiz-answers.md`](../../answer-keys/week-03/session-3.1-quiz-answers.md)*
