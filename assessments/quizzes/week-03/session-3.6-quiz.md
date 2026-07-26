# Session 3.6 Quiz: Week 3 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** In today's pipeline, the `model-gate` job declares `needs: unit-tests`. What is the direct effect of removing that line?

A. The workflow becomes invalid YAML and GitHub Actions refuses to run it at all
B. Both jobs still run and both are still required to merge, but they now run concurrently instead of the model gate waiting for the unit tests to pass first
C. The model-gate job stops being a required status check automatically
D. The unit-tests job starts running twice, once for each job definition

---

**2. (Short answer)** Explain why the pipeline is designed so the unit-tests job runs before the model-validation job, rather than the other way around or in parallel. Connect your answer to a specific idea from earlier in Week 3.

---

**3. (Multiple choice)** A model-validation gate script prints only `AssertionError` on failure, with no accuracy number, no threshold, and no indication of which golden-dataset examples were misclassified. Using this session's "done well vs. done technically" framing, what's the most accurate description of this gate?

A. It's broken and provides no real protection at all
B. It technically enforces the gate correctly, but its failure output fails the "readable to a teammate under pressure" bar
C. This is the correct, minimal way to implement a model gate
D. It should be replaced with a manual review step instead

---

**4. (Scenario)** A pull request changes only the `README.md` in the pricing service's repo — no code, no model file. The `model-gate` job still runs and takes several minutes before the PR can merge. Is this consistent with the fail-fast design in this session, and why or why not?

---

**5. (Short answer)** A teammate argues that running `unit-tests` and `model-gate` in parallel is strictly better because it's faster in wall-clock time when both would have passed anyway. Under what circumstances is that argument wrong, and what does it cost the team when it is?

---

**6. (Scenario)** Six months after this lab, a new engineer joins the team and asks why the repo requires *two* status checks instead of one combined job that runs lint, tests, and the model gate all in a single step. Using ideas from this week (fail-fast, readable failure output, Session 3.1's testing-pyramid thinking), explain the actual trade-off, and which design you'd defend.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-03/session-3.6-quiz-answers.md`](../../answer-keys/week-03/session-3.6-quiz-answers.md)*
