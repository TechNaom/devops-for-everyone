# Session 1.3 Quiz: Version Control at Scale

Six questions, mixed format. Answer from memory first, then check against
[`session-1.3-quiz-answers.md`](../../answer-keys/week-01/session-1.3-quiz-answers.md).

---

**1. (Multiple choice)** In GitFlow, which branch is cut directly from `main` to address an urgent production bug, and merges back into both `main` and `develop` when resolved?

A. `feature/*`
B. `release/*`
C. `hotfix/*`
D. `develop`

---

**2. (Short answer)** Explain, in your own words, why trunk-based development requires feature flags — what problem do they solve that GitFlow's feature branches solve differently?

---

**3. (Multiple choice)** Which of the following is the *best* description of what a monorepo makes easier?

A. Giving each team fully independent release schedules
B. Making a change that spans many projects/services atomically, in one commit
C. Eliminating the need for any CI pipeline
D. Guaranteeing smaller repository size

---

**4. (Scenario)** A team currently uses GitFlow. Their `feature/*` branches routinely live for 3–4 weeks before merging, and roughly once a month a merge into `develop` takes an entire day to resolve conflicts. Leadership wants to increase deployment frequency from monthly to several times a week. Using this chapter's framework, explain what specifically about their current branching model is in tension with that goal, and what change would address it.

---

**5. (Short answer)** Name one real, concrete advantage of a polyrepo setup for an organization running a true microservices architecture, and one real cost it introduces.

---

**6. (Scenario)** A 300-person engineering organization is deciding between a monorepo and a polyrepo. Using the three factors from this chapter's decision framework (team size and structure, deployment frequency/independence needs, cross-team dependency patterns), what two or three questions would you ask this organization before recommending one over the other?

---

*Full answer key with model answers: [`assessments/answer-keys/week-01/session-1.3-quiz-answers.md`](../../answer-keys/week-01/session-1.3-quiz-answers.md)*
