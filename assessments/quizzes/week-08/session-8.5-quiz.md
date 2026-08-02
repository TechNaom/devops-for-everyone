# Session 8.5 Quiz: Progressive Delivery for Models

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-8.5-quiz-answers.md`](../../answer-keys/week-08/session-8.5-quiz-answers.md).

---

**Q1. (Multiple choice)** What is the single biggest limitation of shadow testing (traffic mirroring) for a new model version?

A. It puts real users at risk, because they might see the shadow model's answer
B. It cannot measure real user outcomes — reaction, follow-up questions, churn — because the user never actually saw the shadow model's response
C. It's more expensive to run than a canary rollout
D. It can only be used with stateless models, never with conversational ones

---

**Q2. (Short answer)** A team ran shadow testing on a new model version, saw no meaningful output differences, and shipped it straight to 100% of production traffic in one step. A week later they discovered the new model was significantly worse on non-English queries — a category shadow testing's traffic sample happened to under-represent. Explain what went wrong, and why shadow testing and a gradual canary ramp are not substitutes for each other.

---

**Q3. (Fill in the blank)** Unlike a generic canary rollout, progressive delivery for models can't gate the ramp-up on infrastructure health metrics alone, because a model can be __________ — returning normal 200 responses at normal latency — while its actual output quality quietly gets worse.

---

**Q4. (Multiple choice)** A canary step is running at 2% of traffic and has collected 40 requests. The automated eval score on those 40 requests is below the rollback threshold. What should happen?

A. Roll back immediately — any threshold breach should trigger an automatic rollback
B. Promote anyway — small samples should be ignored entirely
C. Hold — the sample size is too small to reliably distinguish a real regression from noise; a false-positive rollback triggered by 40 requests has a real cost too
D. Increase the traffic percentage immediately to gather more data faster, bypassing the current step's evaluation

---

**Q5. (Scenario)** Explain why "most serious ML platforms run shadow testing first, then a real canary" is a better default than choosing only one of the two. What does each technique catch that the other structurally cannot?

---

**Q6. (Short answer)** Explain how GitOps (Session 8.3/8.4's desired-state-as-Git-commit idea) applies to a canary ramp-up itself, not just to the final "which model version is live" state. What's the benefit of expressing 5% -> 25% -> 100% as a sequence of Git commits rather than as, say, a live dashboard toggle an operator clicks?
