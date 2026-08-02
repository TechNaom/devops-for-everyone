# Session 9.1 Quiz: Cloud Architecture Fundamentals

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-9.1-quiz-answers.md`](../../answer-keys/week-09/session-9.1-quiz-answers.md).

---

**Q1. (Multiple choice)** Which statement best describes the trade-off between a VM, a container, and a serverless function?

A. They're interchangeable — the only real difference is price
B. A VM gives the most control and the most operational burden; a container gives faster packaging and scheduling but still needs an orchestrator; serverless removes most operational burden but constrains execution time, adds cold starts, and expects statelessness
C. Containers always cost more than VMs, and serverless is always the cheapest option regardless of workload
D. GPU compute is just a more expensive VM with no other meaningful differences

---

**Q2. (Short answer)** Explain what a security group actually controls, architecturally, and how that connects to what a load balancer is needed for during a canary or blue-green deployment.

---

**Q3. (Fill in the blank)** __________ storage is fast and low-latency but tied to one instance at a time; __________ storage is durable, cheap at scale, accessed over HTTP, and the natural home for model artifacts and datasets.

---

**Q4. (Multiple choice)** Why does IAM distinguish between a human identity and a machine/service identity?

A. It doesn't — cloud providers only support human user accounts
B. Machine identities (service accounts, instance roles) let systems like CI/CD pipelines and GitOps agents authenticate to a cloud account with their own scoped permissions, without using a human's credentials
C. Machine identities are only used for billing purposes, not for granting permissions
D. Human and machine identities always receive identical permissions by default

---

**Q5. (Scenario)** A team locks down their network carefully — every instance in a private subnet, no public IPs, strict security groups allowing only necessary traffic. But every EC2 instance in the account has the same broad IAM role attached, granting `s3:*` on every resource, because it was faster to set up once than to scope permissions per service. An attacker compromises one low-value internal instance through an outdated dependency — no network path was ever breached. Explain what happens next and why, and what this demonstrates about the relationship between network isolation and IAM.

---

**Q6. (Short answer)** Explain why picking block storage for a dataset that needs to be read concurrently by many training instances is a common real mistake, and what the better choice is and why.
