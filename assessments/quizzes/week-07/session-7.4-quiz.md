# Session 7.4 Quiz: State Management at Scale

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Why does a local `terraform.tfstate` file — one copy per engineer's laptop — break down the moment a second engineer starts working against the same infrastructure?

A. Because Terraform refuses to run at all unless state is stored remotely
B. Because each engineer's local copy can silently diverge from the others, and Terraform has no way to detect that two people are working from two different pictures of reality
C. Because local state files are always corrupted after the first `apply`
D. Because Terraform requires a paid Terraform Cloud account to run `apply` more than once

---

**2. (Short answer)** Explain the difference between what a *remote state backend* fixes and what *state locking* fixes. Why does having one without the other still leave a real problem unsolved?

---

**3. (Scenario)** Two engineers, both pointed at the same remote state (no locking enabled), each run `terraform apply` within a few seconds of each other, and both plans compute that a particular subnet needs to be created. Describe what can happen next, and explain specifically how state locking would have changed the outcome.

---

**4. (Multiple choice)** What is the single biggest risk of using Terraform workspaces for multi-environment state management, compared to separate directories with separate state files?

A. Workspaces don't support remote backends at all
B. Workspaces require a separate `.tf` file to be written for every environment, tripling maintenance work
C. The currently selected workspace is invisible in the configuration files themselves, so an engineer can easily `apply` against the wrong environment without any visible signal that they've done so
D. Workspaces cannot be locked, so every workspace `apply` risks a collision

---

**5. (Short answer)** A team has strict rules about who can run `terraform apply` against production, but the S3 bucket holding production's state file is readable by everyone in the AWS account. Explain why this is still a real security gap, referencing what's actually stored in a Terraform state file.

---

**6. (Scenario)** A platform team put a research team's GPU training-cluster networking and an inference team's production model-serving networking into one shared Terraform state file, for convenience. Explain, concretely, how a networking change made for the research team's benefit could end up breaking the inference team's production traffic — and explain what change to the team's state strategy would have prevented it.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-07/session-7.4-quiz-answers.md`](../../answer-keys/week-07/session-7.4-quiz-answers.md)*
