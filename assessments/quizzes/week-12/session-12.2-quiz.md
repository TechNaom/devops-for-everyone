# Session 12.2 Quiz: RAG & Agent Infrastructure at Scale

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.2-quiz-answers.md`](../../answer-keys/week-12/session-12.2-quiz-answers.md).

---

**Q1. (Multiple choice)** Why can a RAG system pass every model-quality eval from Session 12.1 and still generate a confidently wrong answer in production?

A. Because the model's weights degrade slightly every time it's deployed
B. Because the retrieved context handed to the model — not the model itself — can be stale, incomplete, or wrong, and nothing about weak retrieved context makes the model hedge its tone
C. Because model evals always test on outdated data
D. Because RAG systems don't actually use the model's generation capability at all

---

**Q2. (Short answer)** Explain the judgment call a retrieval confidence threshold is supposed to drive, and why "answer anyway" tends to become the default without anyone deciding it deliberately.

---

**Q3. (Fill in the blank)** A reindexing pipeline needs to record a per-collection __________ timestamp and alert when it exceeds the freshness __________, because a silently-failing reindex job leaves an index that looks healthy on every other signal.

---

**Q4. (Scenario)** `lumen-support`'s `billing` collection reindex job silently failed for 23 days against a 24-hour freshness SLA, while `product` and `legal` reindexed correctly. During that window, 340 billing queries were answered from the stale index, and 61 resulted in an incorrect refund amount. Explain what specifically made this incident take 23 days to notice, and what single signal would have caught it in under an hour.

---

**Q5. (Multiple choice)** Why can't an agent with tool-calling access be trusted to bound its own runaway tool-call loop with a smarter system prompt alone?

A. System prompts don't affect model behavior at all
B. The model that would need to recognize it's looping is the same model that's already looping — the same reason Session 11.4 argues a model can't defend itself against prompt injection
C. Tool-calling agents don't use system prompts
D. Runaway loops only happen when there's no system prompt at all

---

**Q6. (Short answer)** Name the three infra-layer bounds a production agent needs, explain what each one specifically catches, and explain why a tool-call depth limit set without reference to real usage data is "a guess, not a control."
