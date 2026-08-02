# Session 9.2 Quiz: Landing Zones & Account Structure

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-9.2-quiz-answers.md`](../../answer-keys/week-09/session-9.2-quiz-answers.md).

---

**Q1. (Multiple choice)** What is a landing zone, most precisely?

A. A single, heavily locked-down production cloud account
B. A pre-built, opinionated baseline environment — accounts, IAM guardrails, network topology, centralized logging — that new workloads get provisioned into
C. A dashboard that shows which cloud resources exist across all accounts
D. A firewall rule set applied to a single VPC

---

**Q2. (Short answer)** Explain the sense in which a landing zone is "infrastructure as code," given that Session 7.1 defined IaC in terms of a single team's resources like a VPC or a GPU node pool.

---

**Q3. (Multiple choice)** A compromised credential inside Team A's own cloud account, in a properly separated multi-account landing zone, can reach Team B's resources in a different account:

A. Immediately, the same as within a shared account
B. Only if Team B's IAM policies happen to be misconfigured
C. Structurally not at all — there is no cross-account trust path for it to travel across
D. Only during a scheduled maintenance window

---

**Q4. (Fill in the blank)** Organizational __________ group accounts by function or environment, with guardrails attached at the group level so every account placed inside automatically inherits them.

---

**Q5. (Scenario)** A team's official GPU-quota request takes three weeks to approve. Facing a five-day deadline, a manager creates a brand-new cloud account billed to a personal credit card to get GPU capacity same-day. The account has none of the org's centralized logging, network isolation, or IAM guardrails, and security doesn't learn it exists until the bill shows up. Is this a technology failure or a governance failure, and what is the actual fix?

---

**Q6. (Short answer)** Explain why a shared GPU-training account or OU makes particular sense for AI infrastructure, in a way that doesn't apply as strongly to most other kinds of infrastructure.
