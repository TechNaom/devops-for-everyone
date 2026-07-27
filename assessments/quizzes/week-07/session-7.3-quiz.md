# Session 7.3 Quiz: Modules & Reusable Infrastructure

Six questions, mixed format. Answer from memory first, then check against
[`session-7.3-quiz-answers.md`](../../answer-keys/week-07/session-7.3-quiz-answers.md).

---

**1. (Multiple choice)** Which of these best describes the relationship between a Terraform module and a root module calling it, using the function analogy from the lesson?

A. The root module is a copy of the module's code with different values substituted in
B. The module is a function: it takes input variables, does work internally via its own resources, and exposes output values; the root module calls it via a `module` block, the same way calling code invokes a function
C. A module can only ever be called once per Terraform configuration
D. Modules replace the need for `variable` and `output` blocks entirely

---

**2. (Short answer)** Explain, mechanically, why copy-pasting a working `.tf` file into a new environment's folder causes drift over time — and why "the team just needs to be more disciplined about keeping the copies in sync" doesn't actually fix the underlying problem.

---

**3. (Scenario)** A module's author adds a `region` variable with no default, required on every call site, even though 95% of the organization's infrastructure runs in a single region. Explain what's wrong with this design choice, and how a sane default would fix it without removing the ability for the 5% of callers who genuinely need a different region to override it.

---

**4. (Short answer)** A team calls a shared module with `source = "git::https://github.com/our-org/tf-modules.git//gpu-node-pool"` and no `ref` qualifier at all. Explain exactly what determines which version of the module they get, and what could silently go wrong the next time they run `terraform init`.

---

**5. (Scenario)** Four teams at an organization each write their own GPU-node-pool provisioning code independently, with no shared module. Describe at least three concrete, different ways their infrastructure is likely to end up inconsistent, and explain how a shared `gpu-node-pool` module (taking team name, GPU type, count, and priority class as inputs) fixes each one.

---

**6. (Scenario)** You're the architect who designed the `gpu-node-pool` module from question 5. A teammate reports the module silently applied a `priority_class` they didn't expect, and they can't figure out why just by reading their own `module` block. Explain why this happened (in terms of the leaky-abstraction cost of module design), and describe two concrete things you'd change about the module to make this kind of confusion less likely in the future.

---

*Full answer key with model answers: [`assessments/answer-keys/week-07/session-7.3-quiz-answers.md`](../../answer-keys/week-07/session-7.3-quiz-answers.md)*
