# Session 13.4 Quiz: Real-World Case Study Day II + Capstone Build Day II

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-13.4-quiz-answers.md`](../../answer-keys/week-13/session-13.4-quiz-answers.md).

---

**Q1. (Multiple choice)** Why did meridian-health's job scheduler record a failed reindex run as "completed"?

A. The scheduler was configured incorrectly and needed a software update
B. The job caught its own connection failure and exited with a non-zero status, but the scheduler had no rule distinguishing an early, failed exit from a clean run — from its point of view, the job simply ran
C. The scheduler only checks job status once per week
D. Job schedulers cannot detect any kind of failure by design

---

**Q2. (Short answer)** Explain why "the job was marked complete" and "the data is current" are different claims, using meridian-health's incident as the example.

---

**Q3. (Fill in the blank)** The retrieval index was stale for __________ days; roughly __________ clinical queries were served against it; the fix set a freshness SLO of __________ hours.

---

**Q4. (Scenario)** A team's cost-attribution report shows 96% of a sample usage log attributed to a real team, with the remaining 4% bucketed as "internal overhead." They consider M3's cost-attribution bar met. Explain specifically why it isn't, and what they'd need to do instead.

---

**Q5. (Multiple choice)** Why does M3's security work verify M2's tool-gateway enforcement rather than building a new, separate defense?

A. Because a second defense layer would always be redundant and wasteful for any system
B. Because M2 already built the actual enforcement boundary (the gateway allowlist check); M3's job is to prove, with a documented adversarial test, that it holds — not to duplicate infrastructure that already exists
C. Because security is only relevant at the M2 stage, not M3
D. Because verifying is always easier than building, regardless of what's being verified

---

**Q6. (Short answer)** Describe how meridian-health's freshness SLO threshold (26 hours) was chosen, and what general principle that choice illustrates about setting any SLO threshold.
