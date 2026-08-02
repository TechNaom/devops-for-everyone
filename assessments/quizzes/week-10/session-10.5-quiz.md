# Session 10.5 Quiz: Incident Response & Chaos Engineering

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-10.5-quiz-answers.md`](../../answer-keys/week-10/session-10.5-quiz-answers.md).

---

**Q1. (Multiple choice)** Why is detecting an incident from an automated alert (golden signals, SLO burn rate) better than detecting it from a customer complaint?

A. Customer complaints are always false positives
B. It's faster, less noisy, and carries scope/severity information a single complaint can't
C. Automated alerts never require an incident commander
D. It removes the need for a runbook

---

**Q2. (Short answer)** Explain why the incident commander is not automatically the best debugger in the room, and what specifically goes wrong when one person tries to do both jobs at once.

---

**Q3. (Fill in the blank)** During an active outage, __________ before root-cause analysis is usually the correct order — a __________ that restores service is often a better first move than diagnosing the failure live.

---

**Q4. (Multiple choice)** What does a clear escalation path need to define, at minimum?

A. Only who gets paged first
B. A primary, a secondary, and a defined timeout before escalation triggers
C. A rollback plan and a blast radius
D. A postmortem template

---

**Q5. (Scenario)** A team's chaos experiment kills a random pod in production with no advance notice, no defined blast radius, and no one specifically watching for the outcome — the on-call engineer only finds out because an alert fires. Explain what's actually wrong with this experiment, using the four requirements of properly-run chaos engineering.

---

**Q6. (Short answer)** A model-serving platform's on-call team has only ever run game days against stateless web services. Explain, using the "12-minute rollback" scenario, what specific kind of gap this leaves untested, and why a generic web-service game day wouldn't have caught it.
