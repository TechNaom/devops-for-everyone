# Session 7.2 Quiz: Terraform Fundamentals

Six questions, mixed format. Answer from memory first — the answer key is a
separate file so you can self-check honestly.

---

**1. (Multiple choice)** What is the actual job of a Terraform provider?

A. It stores the state file remotely so multiple people can collaborate.
B. It's a plugin that translates Terraform's generic engine into calls against one specific API, like AWS, GCP, or Kubernetes.
C. It's the file that records what infrastructure Terraform believes currently exists.
D. It automatically converts a resource block into a data source when the resource already exists.

---

**2. (Short answer)** Explain why `terraform plan` is described as the single
biggest safety feature the tool has. What three things does it compare, and
what specifically does it show you before anything real happens?

---

**3. (Scenario)** A teammate says: "I just opened `terraform.tfstate` in a
text editor and fixed a value that looked wrong, so our next `plan` should be
clean now." Explain what could actually go wrong here, and what they should
have done instead.

---

**4. (Multiple choice)** A configuration needs to reference an AMI published
by the cloud provider, which the configuration should never create, modify,
or delete. What should this be declared as?

A. A `resource` block, since it needs to appear in the configuration.
B. A `data` source, since the configuration only reads it and never owns its lifecycle.
C. A `variable`, since AMI IDs change between regions.
D. An `output`, since it's a value other configurations might need.

---

**5. (Short answer)** You're writing a reusable Terraform configuration for a
GPU training instance across three environments (dev, staging, prod). Explain
what belongs in a `variable` versus what's safe to hardcode, and explain
specifically why an AMI ID variable might deliberately be given no default
value.

---

**6. (Scenario)** A Terraform configuration's `plan` output shows:

```text
  # aws_instance.gpu_trainer must be replaced
-/+ resource "aws_instance" "gpu_trainer" {
      ~ ami           = "ami-0111111111111" -> "ami-0222222222222" # forces replacement
        instance_type = "g4dn.xlarge"
    }
```

Explain what `-/+` means here, why changing the AMI forces a replacement
instead of an in-place update, and why it matters that this shows up in
`plan` output before anyone runs `apply`.

---

[Answer key](../../answer-keys/week-07/session-7.2-quiz-answers.md)
