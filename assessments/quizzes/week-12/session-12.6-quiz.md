# Session 12.6 Quiz: Week 12 Lab — Mini Build Day

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.6-quiz-answers.md`](../../answer-keys/week-12/session-12.6-quiz-answers.md).

---

**Q1. (Multiple choice)** Why does `evaluate_eval_gate` never compute a single blended "overall accuracy" number across all suites?

A. Blended numbers are too slow to compute at scale
B. An aggregate is exactly the kind of number that can hide a critical-suite regression underneath a healthy-looking average — Session 12.3's central point, made concrete — so the gate checks every suite against its own tolerance and blocks on any breach instead
C. Blended numbers are only useful for non-critical suites
D. The eval gate doesn't need to check every suite, only the critical ones

---

**Q2. (Short answer)** In this session's worked dataset, the canary's blended aggregate across all four regional segments looks entirely healthy — error rate, p99 latency, and cost per request are all comfortably under their aggregate ceilings. Explain what the aggregate is hiding, and why a canary gate that only checks the aggregate would have produced the wrong verdict.

---

**Q3. (Fill in the blank)** The `eu-enterprise` segment carries only __________ of the 8,600 total canary requests — under 13% of traffic — but its own p99 latency is __________ against a __________ segment ceiling, invisible in a blended average dominated by three much larger, healthier segments.

---

**Q4. (Scenario)** In this session's dataset, the eval gate returns `PASS` and the canary gate returns `BLOCK` on the `eu-enterprise` segment. Explain why `decide_promotion` returns `ROLLBACK` rather than `HOLD`, and what would have to be different about the eval gate's result for `HOLD` to be the correct verdict instead.

---

**Q5. (Multiple choice)** Why does the data-sufficiency check (minimum canary duration and minimum total requests) need to run before any threshold check, not after?

A. It's a performance optimization — checking data sufficiency first is computationally cheaper
B. A canary that hasn't run long enough or seen enough traffic yet can't produce a trustworthy `PASS` or `BLOCK` verdict in either direction — returning `INSUFFICIENT_DATA` up front prevents a premature decision, the same discipline a real eval suite has to apply to its own results before they can be trusted
C. Threshold checks are only meaningful for the `us-west` segment
D. Data-sufficiency checks replace the need for segment-level threshold checks entirely

---

**Q6. (Short answer)** Explain what a "done technically" version of `evaluate_canary_gate` would look like against this session's dataset, what result it would report, and why every non-`PROMOTE` decision's `reasoning_trail` needs to name the specific blocking suite(s) or breaching segment(s) rather than just "a gate failed."
