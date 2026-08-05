# Session 11.4 Quiz: Prompt Injection Defense at the Infrastructure Layer

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-11.4-quiz-answers.md`](../../answer-keys/week-11/session-11.4-quiz-answers.md).

---

**Q1. (Multiple choice)** Why can't prompt injection be "solved" the way parameterized queries solved SQL injection?

A. Because LLMs are too new for a fix to exist yet
B. Because a natural-language prompt has no protocol-level boundary between instructions and data the way SQL has between a query and its parameters — the model's entire function is to follow instructions found in text, wherever they appear
C. Because prompt injection only affects poorly-trained models
D. Because parameterized queries were never actually effective against SQL injection either

---

**Q2. (Short answer)** Explain the difference between what belongs at the application layer versus the infrastructure layer for prompt injection defense, and why infrastructure's job is not actually to prevent the injection itself.

---

**Q3. (Fill in the blank)** The single highest-leverage infrastructure control against prompt injection is least-privilege __________ scoping — a tool that was never granted can't be invoked by an injected instruction no matter how convincing it is.

---

**Q4. (Scenario)** An agent with a `send_email` tool is fully fooled by an injected instruction hidden in a document it's processing, and issues a `send_email` call to an attacker-controlled address in good faith. The call is rejected before it reaches an SMTP server because the destination domain was never on the agent's egress allowlist. Explain what this scenario demonstrates about the relationship between a successful injection and actual damage, and name the specific infrastructure control that did the work here.

---

**Q5. (Multiple choice)** Which statement best explains why rate limiting an AI agent's tool calls is described as both a security control and a cost control?

A. Rate limiting is only relevant to billing, not security
B. An injected instruction that triggers a runaway tool-call loop is simultaneously an unauthorized-action problem and an unbounded-spend problem, so the same bound addresses both at once
C. Rate limiting prevents the model from being tricked in the first place
D. Rate limiting only matters for agents that don't have any other infra controls

---

**Q6. (Short answer)** A teammate argues that since application-layer defenses (like system-prompt hardening) exist, infrastructure-layer controls like tool scoping and egress filtering are redundant and not worth the engineering effort. Explain what's wrong with that argument.
