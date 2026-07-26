# Session 4.5 Quiz: Container Registries

Six questions, mixed format. Answer from memory first, then check against
[`session-4.5-quiz-answers.md`](../../answer-keys/week-04/session-4.5-quiz-answers.md).

---

**1. (Multiple choice)** Why is deploying production from an image's `latest` tag risky?

A. `latest` images are always larger than versioned ones
B. `latest` is a mutable pointer, so it doesn't tell you which specific build is actually running, and it isn't reproducible
C. Registries refuse to serve `latest` tags to production hosts
D. `latest` images cannot be scanned for vulnerabilities

---

**2. (Short answer)** Explain the difference between a tag and a digest for a container image, and why only one of the two is a reliable way to answer "exactly which image is running in production right now?"

---

**3. (Scenario)** A team's pipeline rebuilds a fresh Docker image from source separately for the staging deploy and again for the production deploy, using the same git commit. A production incident occurs that never reproduced in staging, and a teammate says "that's impossible, it's the same commit." Explain why it's not actually impossible, and describe the pipeline change (in terms of image promotion) that would close this gap.

---

**4. (Short answer)** Design a tagging convention for a brand-new service, from scratch: what gets tagged automatically on every build, and what additional tag gets applied, and when, for an official release?

---

**5. (Scenario)** You're designing a retention policy for a registry that holds both semantic-version release tags and a SHA tag for every commit that passes CI. Describe a concrete policy: what gets kept indefinitely, what gets kept only for a limited window, and what governs when something is finally deleted.

---

**6. (Scenario)** You're an architect asked why your organization runs a private container registry instead of just pulling everything from Docker Hub. Give two concrete, technical reasons (not "it's more secure").

---

*Full answer key with model answers: [`assessments/answer-keys/week-04/session-4.5-quiz-answers.md`](../../answer-keys/week-04/session-4.5-quiz-answers.md)*
