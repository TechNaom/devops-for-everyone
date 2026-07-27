# Session 7.1 Quiz: Why Infrastructure as Code

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-7.1-quiz-answers.md`](../../answer-keys/week-07/session-7.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What is the core problem with "click-ops" — manually configuring infrastructure through a cloud console?

A. It's always slower than writing a script
B. It leaves no durable, reviewable record of what was configured, why, or by whom
C. Cloud consoles don't support GPU resources
D. It's impossible to click the same configuration twice

---

**Q2. (Short answer)** Define configuration drift precisely, in terms of declared state and observed state. Why is drift, in the meaningful sense this chapter uses the term, undetectable in an environment that's pure click-ops with no IaC in place?

---

**Q3. (Fill in the blank)** IaC buys four concrete things click-ops structurally cannot: __________, code review for infrastructure changes before they take effect, a single __________ __ __________, and disaster recovery that's a rehearsable procedure instead of an act of memory.

---

**Q4. (Multiple choice)** What distinguishes declarative IaC from imperative IaC?

A. Declarative IaC is always written in YAML; imperative IaC is always written in a general-purpose language
B. Declarative IaC describes desired end state and lets the tool reconcile reality to match it; imperative IaC is a sequence of steps with no memory of what it already did
C. Imperative IaC is idempotent by default; declarative IaC is not
D. There is no meaningful difference — both produce identical infrastructure every time

---

**Q5. (Scenario)** A monthly drift check on a shared GPU platform reports: (a) a GPU node pool's `count` changed and its `cost-center` tag disappeared, (b) a security group gained port 22 open to `0.0.0.0/0`, and (c) a storage bucket's `public_read` flag flipped from `false` to `true` with its `cost-center` tag also missing. Explain why these three findings don't carry equal weight, and how you'd prioritize responding to them.

---

**Q6. (Short answer)** Explain why GPU quota drift and cost-attribution tagging are specifically harder problems for AI infrastructure than for a typical stateless web service, and why codifying both as reviewable code (rather than relying on people remembering to do them consistently) is the actual fix.
