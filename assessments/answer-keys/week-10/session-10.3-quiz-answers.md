# Session 10.3 Quiz — Answer Key: SLOs, SLAs & Error Budgets

**Q1. Answer: B.**
An SLI is a specific, measured metric — a ratio computed directly from real instrumentation (e.g., percentage of requests under 200ms). A is an SLO (an internal target, not a measurement). C is an SLA (a contractual promise, not a raw measurement). D describes an error budget, which is derived from an SLO, not the SLI itself.

**Q2. Model answer:**
The SLO is set stricter than the SLA so that an internal breach happens, and is noticed, *before* the looser external promise is also breached. If both were set to the same number, the moment the team's own target slipped, the customer-facing contractual promise would be breached simultaneously — there would be no warning window at all, no chance to notice and fix the problem before it costs money or trust. The gap between the two targets is the team's deliberate early-warning room, not slack or an oversight.

**Q3. Model answer:**
Allowed failure = 100% − 99.95% = 0.05% = 0.0005.
Error budget = 43,200 minutes × 0.0005 = 21.6 minutes.
A 99.95% SLO over a 30-day window allows 21.6 minutes of downtime (or SLI-violating time) per month.

**Q4. Model answer:**
Remaining budget = 43.2 − 35 = 8.2 minutes.
As a percentage: 8.2 / 43.2 × 100 ≈ 18.98% of the total budget remaining, with most of the month still to go.
With under 20% of the budget left this early in the window, a reasonable error-budget policy would treat this as budget-exhausted territory and freeze non-critical releases for the remainder of the window — not because of a subjective feeling that the team should "be more careful," but because the number itself says there isn't enough remaining room to safely absorb another incident like the one that just happened before the SLO is breached outright.

**Q5. Answer: B.**
A commonly missed half of the concept: an error budget with room left over is quantified permission to move faster and take more risk, not only a brake to be pulled when things go wrong. A is false because it ignores that green-light function. C is false — error budgets are computed from internal SLOs; SLAs are a separate, looser promise built on top of the same SLI. D is false — the SLO doesn't get permanently lowered because a budget was spent in one window; the budget simply resets at the start of the next window, and the incident that spent it typically drives a fix, not a permanently weaker target.

**Q6. Model answer:**
"200 OK in under 2 seconds" only tells you the system responded, and responded quickly — it says nothing about whether the response was actually correct, grounded, or safe. A fast, technically successful response from an LLM-backed feature can still be a hallucinated, ungrounded, or unsafe answer, and a pure latency/availability SLI structurally cannot see any of that; by that SLI alone, a confidently wrong answer looks identical to a perfect one. A quality-based SLI closes that gap by measuring something about the *content* of the response — for example, the percentage of responses that pass an automated groundedness/relevance check against source documents, or the percentage of responses that don't trigger a safety filter — so that a fast but bad answer is visible as the real reliability failure it is, instead of counting as a clean success.
