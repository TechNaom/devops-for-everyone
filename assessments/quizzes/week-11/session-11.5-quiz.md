# Session 11.5 Quiz: FinOps for AI

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-11.5-quiz-answers.md`](../../answer-keys/week-11/session-11.5-quiz-answers.md).

---

**Q1. (Multiple choice)** Why is an idle GPU a structurally different cost problem than idle CPU capacity in an autoscaled fleet?

A. GPUs are always more expensive per hour than CPUs, regardless of utilization
B. An allocated GPU's hourly cost is fixed by wall-clock allocation time, not by how much of the chip is actually doing useful work — unlike a CPU fleet, which autoscales its size (and cost) down with load
C. GPUs cannot be autoscaled under any circumstances
D. Idle GPU capacity is billed at a discounted rate automatically

---

**Q2. (Short answer)** Explain why "cost per request" for a token-metered LLM API is a genuinely different kind of number than cost per request for a traditional compute-billed endpoint, using a concrete example.

---

**Q3. (Fill in the blank)** Grouping multiple inference requests into a single forward pass to raise GPU utilization is called __________, and it trades added per-request __________ for a lower cost per request.

---

**Q4. (Multiple choice)** Why can't watching "the LLM API bill" as one aggregate monthly number actually manage AI cost?

A. It can't distinguish a popular, worthwhile feature's rising cost from a runaway job quietly burning money — both look like the same rising number
B. Aggregate numbers are always inaccurate
C. LLM providers don't provide monthly totals
D. It removes the need for GPU cost optimization

---

**Q5. (Scenario)** A six-team shared GPU cluster has no per-team cost tagging. A weekend spend spike of $18,000 above baseline happens, and nobody can trace it to a specific team's workload — it gets absorbed as an unexplained anomaly. A similar spike happens again the following month. Explain what the actual unresolved problem is, and why fixing the individual incident without fixing the underlying gap guarantees a repeat.

---

**Q6. (Short answer)** Explain how a prompt-injection incident (Session 11.4) and a FinOps incident can be the same event, and what specific infrastructure would catch the cost damage fastest — faster than a monthly bill review.
