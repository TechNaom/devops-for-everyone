# Session 9.4 Quiz: Building Blocks of an AI Platform

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-9.4-quiz-answers.md`](../../answer-keys/week-09/session-9.4-quiz-answers.md).

---

**Q1. (Multiple choice)** What's the key difference between a model registry and a container registry (Session 4.5)?

A. A model registry doesn't need version tags, since models are already uniquely named
B. A model registry's metadata — lineage and eval scores — is as important as the artifact bytes, because the bytes alone don't say whether the model is any good
C. A container registry can't store large files, so model registries exist purely to handle bigger file sizes
D. There is no meaningful difference — a model registry is just a container registry with a different name

---

**Q2. (Short answer)** Define training/serving skew, and explain concretely why it's one of the hardest bugs to detect in a real ML production system.

---

**Q3. (Fill in the blank)** A __________ __________ eliminates training/serving skew by construction — defining a feature's computation once and making both the training pipeline and the live serving path read from the same store, rather than relying on two separate code paths staying in sync through discipline.

---

**Q4. (Multiple choice)** In a RAG system, what happens when a query is embedded with a different embedding-model version than the one used to index the documents it's being compared against?

A. The vector database throws an error, because the vector dimensions don't match
B. The similarity search silently returns confident, numerically valid, but semantically meaningless results, because comparing vectors from mismatched embedding spaces doesn't raise any error
C. The query is automatically re-embedded with the correct model version before the search runs
D. Nothing — embedding-model version doesn't affect similarity search results in practice

---

**Q5. (Scenario)** A recommendation model's offline training pipeline computes `days_since_last_purchase` by converting a purchase timestamp to the user's local timezone before subtracting from now. Months later, an engineer refactors the *live serving path* for performance reasons and switches that same feature's computation to use UTC directly, skipping the local-timezone conversion. The change passes code review — it looks like a small, sensible simplification. Explain what happens to the model's predictions as a result, why no alert or error fires, and what kind of platform-level building block would have prevented this specific failure by construction.

---

**Q6. (Short answer)** Explain why model registries, feature stores, and vector-DB infrastructure should be built as platform-level components rather than something each AI team builds for itself — connect your answer to Session 9.3's paved-road argument, and specifically to why the failure mode these building blocks prevent is worse than a typical duplicated-effort cost.
