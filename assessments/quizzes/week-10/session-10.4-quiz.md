# Session 10.4 Quiz: Observability for AI Systems

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-10.4-quiz-answers.md`](../../answer-keys/week-10/session-10.4-quiz-answers.md).

---

**Q1. (Multiple choice)** Why does an LLM-serving system need to track cost per request, rather than relying on a monthly bill?

A. Because monthly bills are usually inaccurate
B. Because unlike most API calls, an LLM call's cost varies directly with input and output token count, so a cost problem needs to be caught and attributed while it's happening, not inferred weeks later
C. Because per-request tracking is required by cloud providers' terms of service
D. Because monthly bills don't include tax

---

**Q2. (Short answer)** Explain why a token-cost spike from a prompt-template bug can be completely invisible to every traditional golden signal (latency, error rate, traffic).

---

**Q3. (Fill in the blank)** A single blended p99 latency number across a multi-model gateway can hide which specific __________ is actually regressed, especially if that one isn't the majority of traffic.

---

**Q4. (Scenario)** A model's serving code, weights, and infrastructure haven't changed in months, but its real-world answer quality has been quietly declining. No error rate has moved, no exception has been thrown. Explain what's most likely happening here, how it connects to Session 9.4's training/serving skew concept, and why this is a genuinely different failure mode from a bug.

---

**Q5. (Multiple choice)** Which statement best describes why hallucination/quality monitoring is harder than the other AI observability signals in this chapter?

A. It requires more expensive compute infrastructure than latency or cost tracking
B. There's no exception thrown and no non-200 status code when a model confidently states something false, so the system itself has no built-in signal that anything went wrong
C. It only matters for very large models
D. It can only be measured once a quarter

---

**Q6. (Short answer)** A teammate proposes using regeneration-request rate as the single source of truth for whether a model's answer quality has degraded. Explain a concrete way that signal can fail to reflect reality, and what a more mature monitoring setup would do instead.
