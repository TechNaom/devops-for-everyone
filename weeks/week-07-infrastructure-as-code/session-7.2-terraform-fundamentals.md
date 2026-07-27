# Session 7.2: Terraform Fundamentals

**Week:** 7 — Infrastructure as Code
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 7.1 made the case for infrastructure as code in the abstract: drift, the "it works on my cloud console" problem, the gap between what your infrastructure *actually* is and what anyone can see written down anywhere. This chapter is where that case turns into a tool. Terraform is the thing most teams reach for to close that gap — not because it's the only option, but because its core model (declare what should exist, let a plan-then-apply workflow reconcile reality to match it) has become the default vocabulary for infrastructure as code, the same way Kubernetes became the default vocabulary for container orchestration.

Everything in this chapter builds toward one habit: **you declare desired state, Terraform tells you exactly what it's about to do before it does it, and it keeps a record of what it believes exists so the next `plan` can be an honest diff instead of a guess.** That middle piece — `plan` as a mandatory dry run — is the single biggest safety feature the tool has, and it's worth understanding deeply before you ever run `apply` against anything that costs money or matters, which in an AI infrastructure context usually means a GPU.

---

## Part 1: Providers and Resources — The Two Building Blocks

Terraform itself doesn't know anything about AWS, GCP, Kubernetes, or any specific API. It's a generic engine for "declare desired state, diff it against reality, reconcile." Everything it actually knows about a specific system comes from a **provider**.

A **provider** is a plugin that translates Terraform's generic engine into calls against one specific API — the AWS provider knows how to call AWS's API, the Kubernetes provider knows how to call the Kubernetes API server, the GCP provider knows how to call GCP's API. Declaring a provider is the first thing almost every Terraform configuration does:

```hcl
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}
```

<div class="what-is">
<span class="label">What is... the actual division of labor between Terraform "core" and a provider?</span>
Terraform core handles the parts that are the same regardless of what you're managing: parsing your configuration, building a dependency graph between resources, computing a diff between desired and current state, and walking that graph to create/update/destroy things in the right order. A provider handles everything specific to one API: what a "resource" even means in AWS terms, what authentication looks like, which HTTP calls to make to create an EC2 instance versus a Kubernetes Deployment versus a DNS record. This is exactly why Terraform can manage wildly different systems with one consistent workflow — the workflow lives in core, the API-specific knowledge lives in the provider, and you can mix multiple providers (AWS *and* Kubernetes *and* Datadog) in one configuration.
</div>

Once a provider is declared, a **resource** is the declarative unit everything else is built from: "this exact thing should exist, with these exact attributes." Not "run this command to create a thing" — a statement of *desired end state*, phrased declaratively rather than as a sequence of steps.

```hcl
resource "aws_instance" "gpu_trainer" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "g4dn.xlarge"

  tags = {
    Name = "gpu-training-node"
  }
}
```

Read that block literally: "there should exist an `aws_instance` resource, known to this configuration as `gpu_trainer`, with this AMI, this instance type, and this tag." Nothing here says *how* to create it — no API call sequence, no retry logic, no "wait for it to reach the running state." That's the provider's job, hidden behind the resource block. Your job is only to describe what should exist; Terraform and the provider figure out the mechanics of getting there.

<div class="real-world-note">
The resource type name has a pattern worth internalizing: <code>&lt;provider&gt;_&lt;thing&gt;</code> — <code>aws_instance</code>, <code>aws_s3_bucket</code>, <code>kubernetes_deployment</code>, <code>google_compute_instance</code>. The prefix tells you which provider owns it before you've even looked anything up, which matters once a real configuration has a dozen resource types from two or three providers side by side.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>

- A **provider** is a plugin translating Terraform's generic engine into calls against one specific API (AWS, GCP, Kubernetes, ...).
- A **resource** is the declarative unit: "this exact thing should exist with these exact attributes" — not a sequence of steps.
- Terraform core handles the graph/diff/reconcile workflow; the provider handles everything API-specific underneath a resource block.
</div>

---

## Part 2: The Core Workflow — `init`, `plan`, `apply`, `destroy`

Four commands cover almost everything you do day to day with a Terraform configuration, and they run in a deliberate order for a reason.

**`terraform init`** downloads the providers your configuration declares and sets up the local working directory (including, eventually, wiring up remote state — covered properly in Session 7.4). You run it once per new configuration, and again whenever you add or change a provider. Nothing about your actual infrastructure changes when you run `init` — it's entirely local setup.

**`terraform plan`** is where the real value of the tool lives. `plan` compares three things — your configuration's desired state, Terraform's state file (what it believes currently exists), and, for many providers, a live check against the real API — and prints exactly what it would do to reconcile them, **without doing any of it**. Every line is prefixed with a symbol that tells you the action: `+` to create, `-` to destroy, `~` to update in place, and `-/+` for destroy-and-recreate (some attributes, like an EC2 instance's AMI, can't be changed in place — changing them forces Terraform to destroy the old resource and create a new one).

```text
Terraform will perform the following actions:

  # aws_instance.gpu_trainer will be created
  + resource "aws_instance" "gpu_trainer" {
      + ami           = "ami-0abcdef1234567890"
      + instance_type = "g4dn.xlarge"
      + id            = (known after apply)
      + public_ip     = (known after apply)
    }

Plan: 1 to add, 0 to change, 0 to destroy.
```

<div class="real-world-note">
<strong>This is the single biggest safety feature Terraform has.</strong> `plan` is a dry run — nothing real happens, nothing costs money, nothing gets destroyed, until you explicitly run `apply` and confirm it. It means the question "what is this change actually going to do to my infrastructure" has an honest, mechanically-generated answer you can read *before* committing to it, instead of a guess based on reading the config and hoping. A destroy-and-recreate (`-/+`) buried in a plan for something you expected to be a small in-place update is exactly the kind of thing `plan` exists to surface before it happens to a running GPU fleet, not after.
</div>

**`terraform apply`** re-runs the same plan and, after you confirm it (or pass `-auto-approve` in a CI pipeline that's already gated some other way), actually calls out to the provider's API to create, update, or destroy the real resources. This is the only one of the four commands that changes anything in the real world.

**`terraform destroy`** is the mirror image of `apply` for the whole configuration: it plans and then executes the deletion of every resource Terraform manages in this configuration's state. It's genuinely destructive and genuinely irreversible for most resource types — there's no "undo" once a cloud provider has deleted a disk.

<div class="what-is">
<span class="label">What is... why does the workflow insist on this specific order, instead of letting you just "apply" directly?</span>
Nothing technically stops you from running `apply` without ever looking at a `plan` — `apply` computes and shows you a plan as part of running, and then asks for confirmation. The discipline the workflow is teaching is: **read the plan output before you type "yes."** A config typo, a variable that resolved to the wrong value, a resource block you forgot you'd have to destroy-and-recreate rather than update in place — all of these show up as a line in `plan` output that's easy to miss if you're in the habit of confirming on autopilot, and easy to catch if you're in the habit of actually reading it. The tool gives you the safety net; using it is still a habit you have to build.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>

- `init` sets up providers locally; nothing about real infrastructure changes.
- `plan` is a dry run that diffs desired state against the state file (and often live reality) and prints exactly what would happen — `+` create, `-` destroy, `~` update, `-/+` destroy-and-recreate — without doing any of it.
- `apply` re-runs the plan and, on confirmation, actually executes it against the real provider API.
- `destroy` plans and executes deleting everything the configuration manages — irreversible for most resource types.
</div>

---

## Part 3: The State File — Terraform's Record of What It Believes Exists

Everything in Part 2 quietly depended on one thing: Terraform has to know what already exists in order to compute a diff against what should exist. That record is the **state file** — by default, a JSON file named `terraform.tfstate`, sitting in your working directory after the first `apply`.

The state file maps every resource block in your configuration to the real-world object it corresponds to — for `aws_instance.gpu_trainer`, the state file records the actual instance ID AWS assigned, its actual current attributes as of the last time Terraform checked, and enough metadata to look it up again. **`plan`'s diff is only as honest as the state file is accurate.** If the state file says an instance exists with a given ID and AWS's API agrees, `plan` can correctly report "no changes." If someone deleted that instance by hand in the AWS console, Terraform's next `plan` (or an explicit `terraform refresh`) is what surfaces the mismatch — this is exactly the "drift" Session 7.1 introduced, made concrete: the state file is what Terraform believes, the cloud console is what's actually true, and IaC's whole job is keeping those two from silently diverging.

<div class="what-is">
<span class="label">What is... why is hand-editing the state file dangerous?</span>
The state file isn't just a cache you can safely regenerate — it's the only thing linking your configuration's resource names to the real-world objects they correspond to. Hand-editing it (or deleting an entry, or copying it between environments carelessly) can make Terraform believe a resource exists when it doesn't, or doesn't exist when it does, or believe the wrong real-world object corresponds to a resource block. The practical failure mode is ugly: a `plan` that looks clean because the state file lies convincingly, followed by an `apply` that tries to create a duplicate of something already running, or — worse — destroys a real resource because state now says it's "unmanaged" when it very much still exists and still matters. Terraform ships a narrow set of state subcommands (`terraform state mv`, `terraform state rm`, `terraform import`) specifically so you never have to open the JSON file directly; if you're editing `terraform.tfstate` in a text editor, that's a signal to stop and use one of those instead.
</div>

<div class="real-world-note">
This chapter deliberately doesn't get into <em>where</em> the state file should live for a real team — a local file works for one person experimenting, and breaks immediately the moment a second person needs to run `apply` against the same infrastructure, because now there are two different local files each convinced they're the source of truth. Session 7.4 (State Management at Scale) is entirely about the fix: remote state, locking, and multi-environment state strategy. For this chapter, the one fact to hold onto is narrower and more fundamental: <strong>the state file is Terraform's memory of reality, `plan` is only trustworthy to the extent that memory is accurate, and hand-editing that memory is how it stops being accurate.</strong>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>

- The **state file** is Terraform's record of what it believes currently exists — real IDs, real attributes, mapped back to your configuration's resource names.
- `plan`'s diff is only as trustworthy as the state file is accurate; a resource changed or deleted outside Terraform is exactly the "drift" this whole discipline exists to catch.
- Hand-editing the state file directly is dangerous — it can desynchronize Terraform's belief from reality in ways that surface as a bad `apply`, not an obvious error. Use `terraform state` subcommands or `terraform import` instead.
</div>

---

## Part 4: Data Sources vs. Resources — Reading vs. Creating

Not everything a configuration needs to reference is something Terraform should create. A **data source** reads information about something that already exists — created by hand, by another team, by another Terraform configuration entirely — without taking any ownership of it or ever destroying it.

```hcl
data "aws_ami" "deep_learning" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["Deep Learning AMI GPU*"]
  }
}

resource "aws_instance" "gpu_trainer" {
  ami           = data.aws_ami.deep_learning.id
  instance_type = "g4dn.xlarge"
}
```

The distinction is the whole point: `resource` means "Terraform owns this — it will create it, and `terraform destroy` will delete it." `data` means "Terraform only reads this — it looks it up fresh on every `plan`, but never creates, modifies, or destroys it." A shared VPC that a platform team manages, a pre-existing AMI published by a cloud provider, a DNS zone that another configuration owns — all textbook data sources: things your configuration needs to *reference*, not things it should be responsible for the lifecycle of.

<div class="what-is">
<span class="label">What is... what actually goes wrong if you use a resource block where a data source belongs?</span>
Declaring something as a `resource` when it already exists and is managed elsewhere means Terraform now believes it owns that object's lifecycle — the next `terraform destroy`, or even a targeted destroy of just that resource, will try to delete something other teams or other systems depend on, possibly something Terraform didn't even create in the first place (which usually fails loudly on `apply`, complaining the resource already exists — but not always, and not always loudly). The data-source/resource distinction is really a question about ownership: "does *this* configuration get to decide whether this thing lives or dies?" If the honest answer is no, it belongs in a `data` block, full stop.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>

- A **data source** reads information about something that already exists; Terraform never creates, modifies, or destroys it.
- A **resource** is something this configuration owns the full lifecycle of, including deletion on `terraform destroy`.
- The deciding question is ownership: does this configuration get to decide whether the thing lives or dies?
</div>

---

## Part 5: Variables, Outputs & a Worked GPU Example

A configuration with every value hardcoded works exactly once, for exactly one environment. **Variables** are how a configuration accepts input instead of assuming it; **outputs** are how it exposes values other configurations, scripts, or humans need after `apply` finishes.

```hcl
# variables.tf
variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 instance type for the GPU training node"
  type        = string
  default     = "g4dn.xlarge"
}

variable "ami" {
  description = "AMI ID for the GPU training node"
  type        = string
}
```

```hcl
# main.tf
provider "aws" {
  region = var.region
}

resource "aws_instance" "gpu_trainer" {
  ami           = var.ami
  instance_type = var.instance_type

  tags = {
    Name = "gpu-training-node"
  }
}
```

```hcl
# outputs.tf
output "instance_id" {
  description = "ID of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.id
}

output "instance_public_ip" {
  description = "Public IP of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.public_ip
}
```

Notice what changed compared to Part 1's version of this same resource: nothing about instance type or region is hardcoded anymore. `var.region` and `var.instance_type` have sensible defaults but can be overridden per environment (`terraform apply -var="instance_type=g5.xlarge"`, or a `.tfvars` file per environment); `var.ami` has no default at all, deliberately, because an AMI ID is genuinely environment- and region-specific and forcing it to be supplied explicitly is safer than baking in a guess. After `apply`, `terraform output instance_id` and `terraform output instance_public_ip` hand back the two values almost everything downstream actually needs — the ID for referencing this instance from other tooling, the IP for actually reaching the GPU box to kick off a training run.

<div class="real-world-note">
This is the same "declare a capability, not a specific implementation" instinct Week 6 covered for Kubernetes PersistentVolumeClaims — a variable lets a configuration say "I need an instance type, here's a reasonable default" without hardcoding one specific value that only works in one specific environment, and an output is exactly what lets a downstream configuration, a CI pipeline, or a training script consume "whatever instance got created" without needing to know its ID in advance.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>

- **Variables** let a configuration accept input (with or without a default) instead of hardcoding values that only work for one environment.
- **Outputs** expose values — like a provisioned instance's ID or IP — for other configurations, scripts, or humans to consume after `apply`.
- A GPU instance's `ami` is a good example of a variable that should have no default: it's genuinely environment-specific, and forcing an explicit value is safer than silently guessing one.
</div>

---

## Points to Remember

- **A provider is a plugin translating Terraform's generic engine into calls against one specific API** (AWS, GCP, Kubernetes, ...); a **resource** is the declarative unit — "this exact thing should exist with these exact attributes" — not a sequence of imperative steps.
- **`init` → `plan` → `apply` → `destroy` is the core workflow**, and `plan` is the single biggest safety feature Terraform has: a dry-run diff, printed before anything real happens, that tells you exactly what would be created, changed, or destroyed.
- **The state file is Terraform's record of what it believes currently exists** — `plan`'s diff is only as trustworthy as that record is accurate, and hand-editing it directly is dangerous because it can desynchronize Terraform's belief from reality in ways that surface as a bad `apply`, not an obvious error.
- **A data source reads something that already exists without ever owning its lifecycle; a resource is something this configuration owns, including deletion on `destroy`** — the deciding question is always "does this configuration get to decide whether the thing lives or dies?"
- **Variables and outputs are what make a configuration reusable** instead of hardcoded to one environment — a variable with no default (like an AMI ID) is a deliberate way to force an explicit, environment-specific value rather than silently guessing one.
- **The Core/Pro framing applies here too:** writing a working provider/resource/variable/output configuration for one environment is Core-path fluency; recognizing where a hardcoded value will break the moment a second environment exists, and designing which values genuinely need defaults versus which should force an explicit choice, is the Pro-path, architect-owned extension — the exact thing Session 7.3's modules build on next.

---

## Quick Check: Fill in the Blanks

1. A __________ is a plugin that translates Terraform's generic engine into calls against one specific API, like AWS or Kubernetes.
2. A __________ is the declarative unit stating "this exact thing should exist with these exact attributes."
3. Running `terraform __________` prints exactly what would be created, changed, or destroyed, without actually doing any of it.
4. Terraform's record of what it believes currently exists is called the __________ file.
5. A __________ reads information about something that already exists without ever taking ownership of its lifecycle.

**Answers:** 1. provider — 2. resource — 3. plan — 4. state — 5. data source

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.2-quiz.md`](../../assessments/quizzes/week-07/session-7.2-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.2-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain the relationship between a provider and a resource in Terraform, and why Terraform's core engine doesn't know anything about AWS or Kubernetes directly."*
2. *"Why is `terraform plan` considered the single biggest safety feature of the tool? Walk me through what it actually compares."*
3. *"What is the Terraform state file, and why is hand-editing it directly considered dangerous?"*
4. *"When would you reach for a `data` source instead of a `resource` for something your configuration needs to reference?"*
5. *"Design a small, reusable Terraform configuration for provisioning a GPU training instance — what belongs in variables, what belongs in outputs, and which variable should deliberately have no default?"*

---

## Core path — guided activity

**Fix the Missing Argument and Read the Plan Diff.** You'll be given a small, buggy Terraform-style configuration for a GPU training instance — a required argument is missing and a value is hardcoded that should be a variable — plus a Python script that structurally validates the configuration and simulates a `plan`-style diff against a recorded prior state, since no real `terraform` binary is available in this environment. Full instructions: [`codebase/exercises/week-07/session-7.2/`](../../codebase/exercises/week-07/session-7.2/).

## Pro path — extended challenge

Write a small, multi-resource Terraform configuration for a complete GPU training environment — compute instance, networking, and a storage bucket — with variables and outputs, and reason explicitly about which pieces belong in Terraform's state versus which should be read as data sources. Full instructions: [`chapters/session-7-2-terraform-fundamentals/project/`](../../chapters/session-7-2-terraform-fundamentals/project/).

## What's next

Session 7.3 — **Modules & Reusable Infrastructure** — takes the provider/resource/variable/output building blocks from this chapter and asks the next question: once you've written this configuration once, how do you package it so a whole team can reuse it correctly, instead of copy-pasting `main.tf` into a new folder every time someone needs another GPU instance.
