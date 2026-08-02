# Session 8.2 Quiz: Deployment Strategies

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-8.2-quiz-answers.md`](../../answer-keys/week-08/session-8.2-quiz-answers.md).

---

**Q1. (Multiple choice)** What is the core risk a rolling deployment carries that blue-green and canary both avoid?

A. It costs twice the infrastructure during the rollout
B. It requires a load balancer or DNS layer that most teams don't have
C. There is a window where old and new versions are both serving traffic simultaneously
D. It cannot be automated and always requires a human to trigger each step

---

**Q2. (Short answer)** Explain the specific infrastructure cost trade-off blue-green makes, and why that trade-off is sharper for a GPU-backed model-serving fleet than for an ordinary stateless web service.

---

**Q3. (Fill in the blank)** A __________ deployment routes a small percentage of traffic to the new version and gradually increases it based on observed metrics — giving it the smallest blast radius of the three strategies, but only if the metrics being watched are actually trustworthy.

---

**Q4. (Multiple choice)** A team runs a canary rollout but has no dashboards or alerts covering the specific failure mode a bad release would cause — they just wait a fixed 10 minutes at each traffic percentage and advance regardless. What is this setup actually equivalent to?

A. A true canary deployment, since traffic is still split by percentage
B. A blue-green deployment, since the whole fleet eventually gets the new version
C. A slower rolling deployment with extra steps and false confidence
D. A safer strategy than rolling, because at least some traffic is held back initially

---

**Q5. (Scenario)** A team rolls out a new model-serving version using a standard rolling deployment across their GPU fleet. Partway through the rollout, users report that the same multi-turn conversation sometimes gets contradictory answers — a question gets answered one way, then a follow-up in the same session gets an answer that assumes the older model's earlier behavior. Explain what went wrong here in terms of this session's material, and why this failure mode is more dangerous for model serving than for a typical stateless web service using the same rolling strategy.

---

**Q6. (Short answer)** Rolling, blue-green, and canary each have a natural fit for a different kind of service. Pick any two of the three strategies and describe a service profile (stateless vs. stateful, cost-sensitive vs. GPU-backed, tolerant vs. intolerant of mixed-version behavior) where that strategy is the right default — and explain what would go wrong if you used the *other* one instead.
