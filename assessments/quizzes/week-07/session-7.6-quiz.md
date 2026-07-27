# Session 7.6 Quiz: Week 7 Lab — Mini Build Day

Six questions, mixed format, drawing across all five of this week's topics. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A team runs `terraform plan` and it reports that a security group's actual configuration in AWS no longer matches what's declared in the `.tf` files, even though nobody ran `terraform apply` to change it. What is this called, and what does `plan` do about it?

A. This is "state locking" — `plan` will refuse to run until the lock is released
B. This is "drift" — `plan` reports the difference between declared and actual state so a human can decide whether to reconcile it, but it does not change anything by itself
C. This is a Terraform bug — state files should never disagree with reality
D. This is "module versioning" — someone forgot to pin a module's source

---

**2. (Short answer)** The `gpu-training-pool` module built in this session's exercise makes `team_name`, `cost_center`, and `environment` *required* variables with no default, while `capacity_type` is optional with a default of `"on-demand"`. Explain the design judgment behind treating these two groups of variables differently — why do the first three have no sane default, while the fourth does?

---

**3. (Scenario)** `envs/dev/backend.tf` and `envs/prod/backend.tf` both point at the same S3 bucket and the same DynamoDB table, but use different state `key` values. Explain what would go wrong, concretely, if both files used the *same* key instead — walk through what happens the first time someone runs `apply` against dev while someone else is mid-`apply` against prod.

---

**4. (Multiple choice)** Why does the `gpu-training-pool` module's `capacity_type` variable default to `"on-demand"` rather than `"spot"`?

A. On-demand instances are always cheaper for GPU training workloads
B. Spot instances are being deprecated by most cloud providers
C. On-demand is the safer, more expensive default — a caller has to deliberately opt into spot's preemption risk by setting `capacity_type = "spot"` explicitly, rather than being silently opted into a cost-saving trade-off they didn't choose
D. Terraform does not support spot instances as a resource attribute at all

---

**5. (Short answer)** This session's module enforces a mandatory cost-attribution tagging policy through required variables and a validation rule on `extra_tags`, rather than through a written policy document telling every team "please remember to tag your GPU pools." Explain why the validation-rule approach is meaningfully more reliable, using this session's own two shipped bugs (an invalid `capacity_type` value and a missing `cost_center` argument) as part of your answer.

---

**6. (Scenario)** Both of this session's two shipped bugs — `envs/dev/main.tf`'s invalid `capacity_type` value and `envs/prod/main.tf`'s missing `cost_center` — would be caught immediately and loudly by a real `terraform plan` on a real provider. And yet this exercise still ships a Python script, `validate_module_usage.py`, specifically to catch them. Explain why, and contrast this with Session 6.6's Kubernetes manifest bugs (a NetworkPolicy selector typo, a GPU-quota overrun), which were silent even to a *real* `kubectl apply`. What's actually different about the two situations?

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-07/session-7.6-quiz-answers.md`](../../answer-keys/week-07/session-7.6-quiz-answers.md)*
