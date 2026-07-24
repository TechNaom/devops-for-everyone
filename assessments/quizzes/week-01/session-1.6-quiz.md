# Session 1.6 Quiz: Week 1 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A repo has branch protection "enabled" in its settings, requiring one approving review and a passing status check named `Lint and test`. A teammate still manages to push a commit directly to `main` with no PR and no review. Which of the following is the most likely explanation?

A. Branch protection rules on GitHub-style platforms are advisory only and can never actually block a push
B. The required status check's configured name doesn't exactly match the real CI job name, or the rule wasn't actually saved/applied the way the team assumed
C. Direct pushes are always allowed for the first 24 hours after a rule is created
D. The teammate used a different Git client, which bypasses server-side branch protection

---

**2. (Short answer)** Explain why, in the recommended build order for this lab, you add and verify the CI workflow *before* turning on the "require this status check" branch protection setting. What goes wrong if you try to do it in the opposite order?

---

**3. (Multiple choice)** Which of the following postmortem template sections is written with enough specificity to actually resist a shallow, generic answer?

A. "What happened?"
B. "What could we do better?"
C. "Map at least one concrete systemic breakdown to each of Flow, Feedback, and Continual Learning, citing what signal existed (or should have existed) at each stage."
D. "Was anyone at fault?"

---

**4. (Scenario)** Your team's `main` branch requires 1 approving review and a passing CI check, and disallows force-pushes. A senior engineer argues that repo admins should be exempt from these rules "for emergencies." Using this week's ideas about trunk-based development and blameless culture, explain the risk in that exemption, and describe a safer alternative for handling genuine emergencies.

---

**5. (Short answer)** A learner writes a `branching-strategy.md` that says only: "We use trunk-based development. Please follow best practices." Explain, concretely, what's missing that would make this document actually useful to a new team member on their first day.

---

**6. (Scenario)** After configuring everything — protected `main`, a wired CI check, a postmortem template, and a branching-strategy doc — a learner declares the lab "done" without ever opening a pull request or attempting a direct push. Using this session's "done well vs. done technically" framing, explain what's missing, and what specifically they should do before considering the build actually verified.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-01/session-1.6-quiz-answers.md`](../../answer-keys/week-01/session-1.6-quiz-answers.md)*
