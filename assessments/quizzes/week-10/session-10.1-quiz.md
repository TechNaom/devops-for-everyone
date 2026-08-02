# Session 10.1 Quiz: The Three Pillars

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-10.1-quiz-answers.md`](../../answer-keys/week-10/session-10.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What makes metrics cheap to store and query even at very high request volume?

A. They're only collected once an hour
B. They're pre-aggregated numeric values, not individual event records — the same handful of time-series regardless of traffic volume
C. They're stored on cheaper disks than logs
D. They don't need to be alerted on

---

**Q2. (Short answer)** A metric shows error rate spiked from 0.2% to 6% at 14:32. Explain specifically why the metric alone cannot tell you which request failed or why — is this a tooling limitation that a better metrics system could fix, or something more structural?

---

**Q3. (Fill in the blank)** A trace is built from linked __________ — one per service or unit of work a request touched — forming a tree that reconstructs the request's full journey across services.

---

**Q4. (Scenario)** A request passes through 12 microservices. p99 latency is elevated according to the metrics dashboard, but each individual service's own latency metric looks locally unremarkable. With only metrics and no tracing in place, what does the on-call engineer have to do to find the actual bottleneck, and why can't the metrics alone answer the question?

---

**Q5. (Multiple choice)** In a trace, why is the span with the longest raw `duration_ms` in the flat list almost never the actual bottleneck?

A. Longer spans are always measured incorrectly by tracing tools
B. A parent span's duration includes all of its children's time nested inside it, so a span near the root will almost always report the largest raw duration regardless of where the real work happened
C. Duration is measured in different units at different depths of the tree
D. The bottleneck is always the deepest span in the tree, not the longest one

---

**Q6. (Short answer)** Explain why "200 OK, normal latency" is a much weaker signal of correctness for an LLM-serving system than for a typical CRUD service, and what this implies about whether traditional infrastructure metrics are still necessary for AI systems.
