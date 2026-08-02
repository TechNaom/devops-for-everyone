# Session 10.3 Quiz: SLOs, SLAs & Error Budgets

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-10.3-quiz-answers.md`](../../answer-keys/week-10/session-10.3-quiz-answers.md).

---

**Q1. (Multiple choice)** Which of these best describes an SLI?

A. An internal target the team sets for how reliable a service should be
B. A specific, measured metric computed directly from real instrumentation — a fact, not a goal
C. A contractual promise made to customers, usually with financial penalties for missing it
D. The maximum amount of downtime a service is allowed before a postmortem is required

---

**Q2. (Short answer)** Why is an SLO normally set stricter than the SLA for the same underlying indicator? What would be lost if a team set both to the exact same target?

---

**Q3. (Math)** A service has a 99.95% availability SLO measured over a 30-day (43,200-minute) window. Compute the error budget in minutes. Show the arithmetic, not just the final number.

---

**Q4. (Scenario)** A team's monthly error budget is 43.2 minutes. A bad deploy on day 4 of the window causes a 35-minute outage before it's rolled back. Compute the remaining budget in minutes and as a percentage of the total, and explain what a reasonable error-budget policy would say the team should do next.

---

**Q5. (Multiple choice)** Which statement about error budgets is correct?

A. An error budget only ever justifies slowing down or freezing releases — it has no other function
B. A team with error budget consistently left over each month has quantified permission to ship faster and take on more risk, not just a signal to be cautious
C. Error budgets are only meaningful for SLAs, not for internal SLOs
D. Once an error budget is spent for a window, the SLO it was computed from should be lowered permanently

---

**Q6. (Short answer)** Explain why "the API returned 200 OK in under 2 seconds" is a necessary but not sufficient SLI for an LLM-backed feature, and describe what a quality-based SLI for such a feature might actually measure.
