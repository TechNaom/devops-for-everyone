# Session 9.5 Quiz: The LLM Gateway / Routing Layer

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-9.5-quiz-answers.md`](../../answer-keys/week-09/session-9.5-quiz-answers.md).

---

**Q1. (Multiple choice)** What is the main reason to route every application's LLM calls through an internal gateway instead of letting each application call the provider directly?

A. It makes the code shorter in each individual application
B. It shrinks the real credential surface to one place, and centralizes routing, caching, quotas, and cost visibility that would otherwise be reimplemented (or skipped) by every team independently
C. It's required by every LLM provider's terms of service
D. It removes the need for any application to ever handle errors

---

**Q2. (Short answer)** Explain how an LLM gateway turns Session 1.3's filter-then-rank model-selection framework into "live infrastructure." What changes about how model selection happens, compared to an application that hardcodes a specific provider and model?

---

**Q3. (Fill in the blank)** __________-match caching only serves a cached response for literal, identical prompt text; __________ caching compares prompt meaning and can serve a cached response for a similar-but-not-identical prompt.

---

**Q4. (Multiple choice)** What is the central risk of semantic caching, and what single setting manages it?

A. Semantic caching is always slower than calling the provider directly; there is no way to manage this
B. Two prompts that are similar in embedding space aren't guaranteed to warrant the same answer; the similarity threshold controls how much of that risk the cache takes on
C. Semantic caching cannot work at all without a second LLM call to verify each cache hit
D. There is no risk — semantic caching is strictly safer than exact-match caching

---

**Q5. (Scenario)** A team's newly-shipped feature has a bug that causes it to retry a failed LLM call in a tight loop with no backoff. Every team calls the provider directly with its own separate API key. At first only the buggy team's own traffic and bill are affected — until the provider's org-wide rate limit gets tripped, because billing and rate limits turn out to be pooled at the provider level even though credentials are separate, and every other team's LLM calls start failing too, with nobody able to explain why until someone manually correlates logs across teams. Explain what a gateway with per-team rate limits would have done differently, and why "separate credentials" didn't actually mean "separate blast radius" here.

---

**Q6. (Short answer)** Explain why centralizing rate-limiting and quota enforcement at a gateway gives an organization cost visibility and attribution "for free," and how this connects to Session 8.3's auditability argument for GitOps.
