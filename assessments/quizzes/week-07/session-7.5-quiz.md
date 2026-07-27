# Session 7.5 Quiz: Provisioning GPU Clusters & Cost-Aware IaC

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A team's Terraform correctly declares a new `p4d.24xlarge` GPU node pool, and `terraform apply` fails with a quota/capacity error from the cloud provider's API. What does this most likely mean?

A. The team's account doesn't have enough approved quota for this instance family/region, and no amount of retrying the same `apply` will fix it — the constraint is an approval the provider hasn't granted, not a bug in the `.tf` files
B. The Terraform syntax is invalid and needs to be fixed before `apply` will succeed
C. The state file is corrupted and needs to be reinitialized
D. The provider block is missing required authentication credentials

---

**2. (Short answer)** Explain why spot/preemptible GPU instances are a good fit for checkpointed batch training but a bad fit for latency-sensitive live inference. Be specific about what actually happens in each case when the instance is reclaimed.

---

**3. (Scenario)** A platform engineer writes one GPU node-pool Terraform module and hardcodes `capacity_type = "on_demand"` directly into the resource block, reasoning that "we can change it later if a team needs spot." Explain what's wrong with this approach, and what the module should do instead.

---

**4. (Short answer)** A `tags` variable's Terraform `validation` block requires non-empty `team`, `project`, and `environment` keys. An engineer runs `terraform apply` with `tags = { team = "research-ml", project = "llm-pretrain" }` (no `environment` key at all). What happens, and at what point in the process?

---

**5. (Scenario)** A cost-conscious junior engineer argues that requiring mandatory cost-attribution tags on every GPU resource is excessive friction that slows the team down, and proposes making tagging "encouraged in the README" instead of enforced by Terraform. Explain, concretely, why the enforced version is actually the cheaper option overall — reference what happens without enforcement, and when the gap is typically discovered.

---

**6. (Scenario)** A team purchases a 1-year Reserved Instance commitment for a steady-state inference GPU fleet, and separately writes `capacity_type = "reserved"` into their Terraform variable. Explain what actually changes about how the instance launches when `capacity_type` is `"reserved"` versus `"on_demand"`, and what mechanism is actually responsible for applying the discounted rate.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-07/session-7.5-quiz-answers.md`](../../answer-keys/week-07/session-7.5-quiz-answers.md)*
