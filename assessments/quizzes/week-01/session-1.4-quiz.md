# Session 1.4 Quiz: The ML/AI Lifecycle vs. the Software Lifecycle

Mixed format — multiple choice, short answer, and a scenario question.
Answer key: [`session-1.4-quiz-answers.md`](../../answer-keys/week-01/session-1.4-quiz-answers.md)

---

**1. (Multiple choice)** Which statement best describes the key structural difference between the software delivery lifecycle and the ML/AI lifecycle?

A. The ML/AI lifecycle just has more steps, but they're the same kind of steps as software.
B. Software is cyclical while ML/AI is linear.
C. Software's build-once, ship, iterate cadence is largely linear; ML/AI systems can degrade on their own, with no code change, because their behavior depends on data and the real world, not code alone.
D. There is no meaningful difference once both are deployed to production.

---

**2. (Multiple choice)** A team writes CI tests for an LLM-powered feature using `assert response == expected_string`. What is the most likely outcome?

A. This works fine, since LLMs are fully deterministic at temperature 0.
B. The tests will pass reliably because LLM output is always identical for a given prompt.
C. The tests will produce frequent false-positive failures on legitimately good output, since the same input can produce differently-worded (but equally valid) responses.
D. This approach is actually recommended for LLM testing in production CI pipelines.

---

**3. (Short answer)** Explain why "data" is considered a first-class dependency for ML/AI systems in a way that doesn't really apply to traditional software's library dependencies. Name at least one concrete problem this creates that a code review wouldn't catch.

---

**4. (Short answer)** Define drift in your own words, and explain why traditional DevOps monitoring (uptime, latency, error rate, CPU/memory) would not catch it even while it's actively happening.

---

**5. (Scenario)** An LLM-powered support-ticket triage feature passes evaluation against a golden dataset in staging and ships. Three months later, with zero code changes and zero prompt changes, agents notice the suggested categories and drafted replies have gotten noticeably worse. Walk through: (a) what most likely happened, and (b) name one concrete monitoring approach that would have caught this that a standard infrastructure dashboard would not.

---

**6. (Multiple choice)** What replaces exact-match assertions as the primary way to evaluate ML/AI system output?

A. Manual spot-checking only, since automated testing isn't possible for non-deterministic systems.
B. Golden-dataset evaluation using acceptable-range or property-based checks (e.g. similarity thresholds, required content present, forbidden content absent) rather than string equality.
C. Exact-match assertions still work fine; the trick is just running them more often.
D. Unit tests on the model's training code, which fully substitute for output evaluation.
