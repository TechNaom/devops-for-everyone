# Session 9.3 Quiz: Platform Engineering

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-9.3-quiz-answers.md`](../../answer-keys/week-09/session-9.3-quiz-answers.md).

---

**Q1. (Multiple choice)** Why does asking every product engineer to personally learn and correctly operate the full infrastructure stack (containers, Kubernetes, IaC, CI/CD, GitOps, multi-account cloud) not scale?

A. Because that infrastructure is too expensive for most companies to run
B. Because most of that complexity is the same shape for every team's service, so having every team re-solve it independently wastes effort and produces inconsistent, often misconfigured results
C. Because engineers are generally unable to learn more than one tool at a time
D. Because Kubernetes specifically cannot be taught to application engineers

---

**Q2. (Short answer)** Define a "paved road" and explain what specifically it's supposed to reduce for a product engineer requesting a new service.

---

**Q3. (Fill in the blank)** A platform team that wraps existing tools in a slightly different YAML format without reducing what engineers need to understand isn't providing a paved road — it's adding an extra layer of __________ nobody asked for.

---

**Q4. (Multiple choice)** What determines whether an internal platform is actually succeeding, according to this session?

A. Whether its architecture is elegant enough to be presented at an internal engineering conference
B. Whether it has executive sponsorship and an official mandate
C. Whether internal engineers actually choose to use it, because the self-service interface is the product and has to be genuinely easier than the alternative
D. Whether it supports the largest possible number of configuration options

---

**Q5. (Scenario)** A platform team makes their deployment CLI the *only* approved way to deploy any service — every other option is explicitly blocked by policy. A team with a genuinely unusual requirement the CLI doesn't support can't get an exception through any official channel. Explain what this team is likely to do next, and why blocking every alternative usually backfires rather than enforcing consistency.

---

**Q6. (Short answer)** Explain why a generic internal developer platform that only knows how to deploy stateless web services doesn't automatically serve an AI team's real needs — name at least two specific capabilities it's likely missing.
