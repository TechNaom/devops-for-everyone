# Session 1.1 Quiz: What DevOps Actually Is (and Isn't)

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Which of the following best describes the historical origin of the "wall of confusion"?

A. A literal firewall configuration separating dev and production networks
B. The practical effect of splitting "build it" and "run it" into separate teams with separate, often conflicting incentives and minimal shared context
C. A limitation of early version control systems that prevented Dev and Ops from working in the same repository
D. A term for the security boundary between a company's internal tools and its customer-facing product

---

**2. (Short answer)** Name the Three Ways from the DevOps movement's foundational framing (Kim, Behr, Spafford; later Humble and Willis), and in one sentence each, say what each one is actually optimizing for.

---

**3. (Multiple choice)** A team speeds up its own code review process but doesn't notice that QA is now the permanent bottleneck for every release, because QA's regression-testing process hasn't changed. Which of the Three Ways does this scenario most directly illustrate the *violation* of?

A. Flow — optimizing one stage of the pipeline instead of the whole value stream
B. Feedback — failing to alert the right team when an incident occurs
C. Continual Learning — failing to run a blameless postmortem
D. None of the Three Ways apply to internal process bottlenecks

---

**4. (Scenario)** A company's postmortem process, after every incident, identifies "which engineer caused this" and documents a disciplinary note in that engineer's file. Explain, using the Third Way, why this practice is likely to make future incidents *more* likely, not less — and describe what a blameless alternative would look like instead.

---

**5. (Short answer)** Which of the following statements is the most accurate description of what DevOps is? Explain briefly why the others are myths.

A. DevOps is a specific job title given to whoever manages deployments.
B. DevOps means using Kubernetes, Docker, and a CI/CD pipeline.
C. DevOps is a set of cultural practices and technical disciplines aimed at collapsing the wall between building and running software, regardless of which specific tools are used to do it.
D. DevOps means developers now personally handle all operational work with no dedicated operations expertise involved.

---

**6. (Scenario)** A model that has been running in production for four months starts producing noticeably worse outputs. No code has changed, and no one deployed anything recently. Using the ideas from Part 4 of this session's chapter, explain what's most likely happening here, and why this kind of failure doesn't fit neatly into the "did this change break something" question classic DevOps practice was originally built to answer.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-01/session-1.1-quiz-answers.md`](../../answer-keys/week-01/session-1.1-quiz-answers.md)*
