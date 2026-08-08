# Session 13.2 Quiz: Real-World Case Study Day I

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-13.2-quiz-answers.md`](../../answer-keys/week-13/session-13.2-quiz-answers.md).

---

**Q1. (Multiple choice)** What's the precise difference between a trigger and a root cause?

A. They mean the same thing; "trigger" is just informal language for "root cause"
B. A trigger is what exposed a failure; a root cause is the mechanical reason the system's actual behavior diverged from its intended behavior — testable by asking whether the system would still be one incident away from failing if the trigger never recurred
C. A trigger only applies to security incidents, and root cause only applies to performance incidents
D. The root cause is always whatever happened first in the incident timeline

---

**Q2. (Short answer)** Explain why GPU utilization and GPU memory are different resources for an LLM-serving workload, and why that distinction mattered for halcyon-retail's incident specifically.

---

**Q3. (Fill in the blank)** halcyon-retail's flash sale drove a __________x traffic spike within 12 minutes; the resulting outage lasted __________ minutes and cost roughly __________ failed recommendation requests.

---

**Q4. (Scenario)** A trainee reviewing halcyon-retail's incident writes: "The root cause was that there was no GPU-memory alert configured, so nobody could intervene." Explain specifically why this statement, while true, is mislabeled — and what it should be labeled instead.

---

**Q5. (Multiple choice)** Why wasn't halcyon-retail's incident "just high traffic," given the team had handled bigger CPU-bound spikes before without issue?

A. The flash sale's traffic volume was actually smaller than previous spikes
B. The flash sale wasn't unusual in traffic volume — it was unusual in what actually became the bottleneck (GPU memory instead of CPU), which the existing autoscaling policy wasn't watching
C. Flash sales are inherently different from all other traffic events regardless of resource usage
D. The team had never handled a traffic spike before this incident

---

**Q6. (Short answer)** List the three fixes halcyon-retail's platform team put in place, and explain how the second flash sale six weeks later validated them.
