# Session 11.2 Quiz: Secrets Management

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-11.2-quiz-answers.md`](../../answer-keys/week-11/session-11.2-quiz-answers.md).

---

**Q1. (Multiple choice)** Why is secrets sprawl best understood as a structural problem rather than a discipline problem?

A. Engineers who leak secrets are simply less experienced than average
B. The fastest path to a working credential (an env var, a hardcoded key) has zero built-in rotation, scoping, or audit trail, so the shortcut is structurally the path of least resistance
C. Secrets sprawl only happens at companies without a security team
D. Modern programming languages make it technically impossible to store secrets correctly

---

**Q2. (Short answer)** Beyond encrypting values at rest, what three specific operational capabilities does a real secrets vault (like HashiCorp Vault or AWS Secrets Manager) provide that a plain encrypted key-value store doesn't?

---

**Q3. (Fill in the blank)** A leaked secret with no __________ plan means its blast radius is bounded only by how long it takes to improvise a response under pressure — the difference between roughly 40 minutes and under 2.

---

**Q4. (Scenario)** A team adopts a vault for all their application secrets, but stores the vault's own root token as a single copy in one engineer's personal password manager. Explain what's actually wrong with this setup, using the single-point-of-failure concept from this chapter.

---

**Q5. (Multiple choice)** Why does a leaked, unscoped LLM API key pose a different kind of risk than a leaked, unscoped database credential?

A. LLM API keys are always more expensive to generate than database credentials
B. Every call made with an LLM API key is billed in real time with no natural spend ceiling, so a leak has an unbounded cost dimension a typical database credential leak doesn't
C. Database credentials can't be scoped per service the way LLM API keys can
D. LLM API keys are technically incapable of being stored in a vault

---

**Q6. (Short answer)** Why do the credentials that grant access to a model weights bucket or a fine-tuning dataset store deserve the same vault-backed treatment as any other secret, even though they aren't API keys or database passwords in the traditional sense?
