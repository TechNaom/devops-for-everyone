# Session 7.6: Week 7 Lab — Mini Build Day

**Week:** 7 — Infrastructure as Code
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 7 built the whole discipline of treating infrastructure as something you declare and reconcile, not something you click into existence by hand: why drift between what you declared and what's actually running is the specific failure Infrastructure as Code exists to make visible, through the plan/apply cycle (Session 7.1); the three ingredients of Terraform itself — providers, resources, and state, the record of "what I built last time" that lets `plan` diff desired state against reality instead of guessing (Session 7.2); how a module turns a bundle of resources into a reusable, parameterized interface, and the judgment call between "this should be a variable" and "this should be a hardcoded convention" (Session 7.3); why local state breaks the moment a second engineer is involved, and what remote state, locking, and a deliberate multi-environment strategy actually fix, separately (Session 7.4); and how provisioning GPU capacity specifically adds two more real concerns on top of all of that — spot versus on-demand capacity as a deliberate trade-off, not a cost slider, and a mandatory cost-attribution tagging policy, because untraceable GPU spend is exactly the kind of expensive mistake a platform team can't afford to discover in a monthly cloud bill (Session 7.5). Today, none of that is new information. Today is about proving to yourself that it connects, by designing one small, real, reusable Terraform module — `gpu-training-pool` — parameterized the way a real platform team would parameterize it, called from two different environments to prove it's actually reusable and not just correct in one place, with a mandatory cost-tagging policy enforced by the module's own variable validation rules, and a remote-state-with-locking backend for each environment it's called from.

This is the same instinct Session 6.6 built at the end of Week 6, aimed at a different layer of the stack. There, the discipline was "a whole manifest set has relationships between its objects that a human reviewer, looking at one file at a time, is most likely to miss." Here, that same discipline holds at the Terraform layer: a module that looks correct in isolation, and two call sites that each look correct read on their own, can still both individually violate the module's own declared contract in ways nothing about `kubectl apply`'s "success" output has an equivalent for — a `terraform plan` failure. Except in this exercise environment, there's no real `terraform` binary to produce that failure at all — which means the same mechanical, cross-file verification Session 6.6 taught you to do by hand for Kubernetes manifests is exactly what this session needs a Python script to do in Terraform's place.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is one small, real, reusable module and its two real callers: a `gpu-training-pool` module that any team needing GPU training capacity can call, instantiated once for a research team's dev pool and once for a fine-tuning team's prod pool — proving reuse isn't a slide in a deck, it's the same module, called twice, producing two correctly-different, correctly-tagged outcomes.

**The shape, end to end:**

- **One module, `modules/gpu-training-pool/`.** `variables.tf` declares the interface (`team_name`, `cost_center`, `environment`, `gpu_type`, `instance_count`, `capacity_type`, `extra_tags`); `main.tf` holds the internal resource and the naming/tagging conventions every call site gets for free; `outputs.tf` returns the pool ID, its resolved name, its full resolved tag set, and its capacity type.
- **A mandatory cost-attribution tagging policy, enforced by a variable validation rule, not a policy memo.** `team_name`, `cost_center`, and `environment` are each required (no `default`), each feeding one of four mandatory tags (`Team`, `CostCenter`, `Environment`, `ManagedBy`) the module always sets — and a separate `validation` block on the optional `extra_tags` variable specifically blocks a caller from supplying a key that would silently override any of the four mandatory ones.
- **Two call sites proving real reuse.** `envs/dev/main.tf` calls the module for the research team's dev pool, `capacity_type = "spot"` — a deliberate choice, because dev's fast-iteration training jobs can tolerate a preemption. `envs/prod/main.tf` calls the *same* module for the fine-tuning team's prod pool, `capacity_type = "on-demand"` — the opposite choice, because a long fine-tuning run can't. Same module, same declared interface, two legitimately different outcomes.
- **A remote-state-with-locking backend config, one per environment.** `envs/dev/backend.tf` and `envs/prod/backend.tf` each declare an S3-backed state store with DynamoDB locking (Session 7.4's pattern), sharing one bucket and one lock table but using a **different state key per environment** — so a lock held for a dev `apply` can never block, or be confused with, a prod `apply`.
- **One structural validator, `validate_module_usage.py`.** With no real `terraform` binary available in this environment (a hard constraint of this exercise, not a real-world claim), this script reconstructs the checks a real `terraform plan` would otherwise perform: every required variable present at every call site, no call site passing an argument the module doesn't declare, every literal value inside the module's own allowed sets, every mandatory cost-attribution variable present, and every environment's backend using a distinct state key in a shared bucket and lock table.

<div class="diagram">
System shape

modules/gpu-training-pool/
├── variables.tf   -- team_name, cost_center, environment (required, feed mandatory tags)
│                     gpu_type, instance_count (required)
│                     capacity_type (optional, default "on-demand")
│                     extra_tags (optional, validated against overriding mandatory tags)
├── main.tf        -- naming convention + mandatory_tags local + cloud_gpu_node_pool resource
└── outputs.tf     -- node_pool_id, pool_name, resolved_tags, capacity_type

envs/dev/                                envs/prod/
├── main.tf                              ├── main.tf
│     module "research_dev_pool" {       │     module "finetuning_prod_pool" {
│       source = "../../modules/..."     │       source = "../../modules/..."
│       team_name = "research"           │       team_name = "finetuning"
│       cost_center = "CC-4471"          │       cost_center = "CC-5502"
│       environment = "dev"              │       environment = "prod"
│       gpu_type = "a100"                │       gpu_type = "h100"
│       instance_count = 2               │       instance_count = 8
│       capacity_type = "spot"           │       capacity_type = "on-demand"
│     }                                  │     }
└── backend.tf                           └── backend.tf
      key = ".../dev/terraform.tfstate"       key = ".../prod/terraform.tfstate"
      (same bucket, same lock table,          (same bucket, same lock table,
       DIFFERENT key from prod)                DIFFERENT key from dev)

validate_module_usage.py  --> checks BOTH call sites against variables.tf's contract,
                               and both backend.tf files against each other
</div>

Notice what this deliberately is, and isn't. It isn't a real, applyable Terraform project — there's no real cloud provider plugin, no reachable S3 bucket or DynamoDB table, and `cloud_gpu_node_pool` isn't a resource type any real provider implements. It *is* a real, structurally complete module design, exercising every mechanism this week's other five sessions covered by name: a declared variable interface with sane defaults and validation rules (7.2, 7.3), two real call sites proving reuse rather than copy-paste (7.3), a remote-state-with-locking backend per environment (7.4), and a mandatory cost-tagging policy enforced structurally rather than by convention (7.5). Whether a module and its call sites actually satisfy each other's contracts — and whether two environments' backends are actually scoped safely apart — is exactly what Part 3 walks through.

---

## Part 2: The Build, Step by Step

**Step 1 — Design the module's variable interface before writing a single call site.** Session 7.3's judgment call applies immediately: `team_name`, `cost_center`, `environment`, `gpu_type`, and `instance_count` are variables because they legitimately differ per caller and have no sane universal default; the tag *schema* (the four key names every pool carries) and the naming *pattern* are hardcoded conventions inside `main.tf`, not variables, because consistency there is the entire point.

**Step 2 — Write the cost-attribution enforcement as a validation rule, not a comment.** The whole point of this session's cost-tagging story is that it can't be skipped by accident. Making `team_name`, `cost_center`, and `environment` *required* variables (no `default`) is half of it; the other half is a `validation` block on `extra_tags` that specifically rejects a caller trying to set `Team`, `CostCenter`, `Environment`, or `ManagedBy` through it, so there's no back door around the mandatory tags.

```hcl
variable "extra_tags" {
  type    = map(string)
  default = {}

  validation {
    condition = alltrue([
      for k in keys(var.extra_tags) : !contains(
        ["Team", "CostCenter", "Environment", "ManagedBy"], k
      )
    ])
    error_message = "extra_tags cannot set Team, CostCenter, Environment, or ManagedBy -- those are mandatory cost-attribution tags this module sets itself, and cannot be overridden per call site."
  }
}
```

**Step 3 — Write the module's internals, building the mandatory tags from the required variables.** `locals.mandatory_tags` is built directly from `var.team_name`, `var.cost_center`, and `var.environment`, plus a fixed `ManagedBy = "terraform"` — then merged with any `extra_tags` the caller supplied. Every pool this module ever creates gets these four tags, unconditionally.

**Step 4 — Write two call sites, and make them genuinely different, not just differently named.** `envs/dev/main.tf` and `envs/prod/main.tf` both call the same `source`, but the whole point of this step is that they shouldn't be identical with the serial numbers filed off — dev's research pool uses `spot` (fast iteration, tolerant of preemption), prod's fine-tuning pool uses `on-demand` (a long job that can't be interrupted). If two call sites of the same module are indistinguishable except for a name, that's a sign the module wasn't actually the right abstraction for what's varying.

**Step 5 — Write one backend.tf per environment, sharing infrastructure but not a state key.** `envs/dev/backend.tf` and `envs/prod/backend.tf` point at the same S3 bucket and the same DynamoDB lock table — Session 7.4's point that a *shared* backend infrastructure is fine and expected — but each uses a state `key` scoped to its own environment, so dev's lock can never block, or collide with, prod's.

```hcl
terraform {
  backend "s3" {
    bucket         = "our-org-tfstate"
    key            = "gpu-training-pool/prod/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "our-org-tfstate-locks"
    encrypt        = true
  }
}
```

**Step 6 — Validate the whole module-and-call-site set before trusting it.** With no live cloud account or real `terraform` binary available, a validation script can catch every failure mode a real `terraform plan` would otherwise catch immediately: is every required variable present at every call site, does every call site avoid passing an argument the module never declared, is every literal value inside the module's own allowed sets, is every mandatory cost-attribution variable actually present, and does every environment's backend use its own distinct state key. That script — `validate_module_usage.py` — is part of this session's exercise.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a module with the right variables, the right validation rules, and two call sites that look plausible at a skim — and still ship something that a real `terraform plan` would reject outright the moment anyone actually ran it, with nothing in a quick read of either `.tf` file making that obvious.

**Done technically (passes, but misses the point):** The module's `variables.tf` declares a proper `contains(["spot", "on-demand"], var.capacity_type)` validation rule. `envs/dev/main.tf` sets `capacity_type = "spot-instance"` — a value that reads as plausible (it clearly means "spot"), passes a skim, and would be rejected instantly and loudly by the module's own validation block on a real provider. Separately, `envs/prod/main.tf` supplies `team_name`, `environment`, `gpu_type`, `instance_count`, and `capacity_type` — five values, all correct — and simply never sets `cost_center` at all. Nothing about the file *looks* incomplete; it's five clean, well-formatted argument lines. On a real provider, `terraform plan` would fail immediately with "Missing required argument." In this exercise's environment, with no real Terraform binary to say so, both mistakes sit silently in the files, correct-looking, until something actually checks them.

**Done well (the actual goal):** Every call site's arguments are checked against the module's own declared contract — every required variable present, every value inside its declared allowed set — mechanically, not by a confident skim of five clean-looking lines. The cost-attribution check gets its own dedicated pass, separate from the generic "required variable missing" check, specifically because "this GPU pool has no traceable cost center" is a named, high-stakes failure mode this program has already spent a whole session (7.5) explaining the cost of — it deserves its own message, not a supporting role in a longer list. And the whole module-and-call-site set gets run through something like `validate_module_usage.py` before anyone calls it done, precisely because — unlike Session 6.6's NetworkPolicy-selector and GPU-quota bugs, which were silent even to a real cluster's `kubectl apply` — both of *this* session's bugs would be loud, immediate failures on a real `terraform plan`. The gap here isn't "a real tool would have missed this too" — it's "the real tool that would have caught this instantly isn't available in this environment, so something else has to do its job."

The distinction that matters isn't more files, or more variables — it's whether a call site's arguments were actually checked against the module's declared contract, mechanically, or assumed correct because the `.tf` file reads cleanly. That's the same lesson Session 6.6 taught for a Kubernetes manifest set, now one layer up the stack, with one important twist: this week's bugs are ones a real `terraform plan` would catch loudly and immediately — which is exactly why this exercise's Python validator exists, standing in for a binary this environment doesn't have.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 7's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, the difference between a value that should be a required module variable and a value that should be a hardcoded convention inside the module — not "it depends," but the actual test you'd apply to a specific value like `capacity_type` or the tag-key names? If that's fuzzy, Session 7.3 is worth a second pass.
- When you read `envs/prod/main.tf` for the first time, did the missing `cost_center` argument jump out immediately, or did it take comparing the file line-by-line against `variables.tf`'s required-variable list to notice something wasn't there at all — the same "absence is invisible" lesson this program keeps returning to?
- If someone handed you this exact module and its two call sites right now and asked "would this actually pass `terraform plan` against a real provider," could you answer with real confidence from reading the HCL alone — or would you want `validate_module_usage.py`'s mechanical check (or an actual `terraform plan`, if one were available) to be sure?

This isn't busywork. Week 8 builds directly on top of the assumption that infrastructure is now something you declare, version, and validate before it's ever applied — because Continuous Delivery and GitOps raise the same question at the next layer: once infrastructure and application changes are both just diffs against a declared desired state, what actually decides when, and how, that diff gets promoted from dev to prod safely.

---

## Points to Remember

- **A mandatory cost-attribution policy is only as real as the validation rule enforcing it** — making `team_name`, `cost_center`, and `environment` required variables, and blocking `extra_tags` from overriding the mandatory tag keys, is what turns "please remember to tag your GPU pools" from a policy memo into something a `terraform plan` (or, here, a structural validator standing in for one) actually rejects.
- **Real reuse means two call sites that are legitimately different, not identically named.** `envs/dev` and `envs/prod` calling the same module with deliberately different `capacity_type` values — `spot` for a preemption-tolerant job, `on-demand` for one that isn't — is what proves the module's interface was designed around what actually varies, not just duplicated with new labels.
- **Separate state files per environment means a shared backend, not a shared state key.** `envs/dev/backend.tf` and `envs/prod/backend.tf` can (and should) point at the same S3 bucket and DynamoDB lock table — what has to differ is the state `key`, so a lock held for one environment's `apply` can never touch the other's.
- **This week's two bugs are loud ones, and that's the point.** Unlike Session 6.6's silent NetworkPolicy-selector and GPU-quota bugs, an invalid `capacity_type` value and a missing required `cost_center` argument would both fail `terraform plan` immediately and loudly on a real provider — the reason this exercise still needs `validate_module_usage.py` is that there's no real `terraform` binary in this environment to produce that failure, not that the failure itself is silent.
- **This build reuses every earlier session's rules as one connected system, not five separate facts.** Drift and plan/apply explain why declaring desired state matters at all (7.1); providers/resources/state explain what a module's internals actually are (7.2); the variable-vs-convention judgment call explains this module's interface (7.3); remote state and locking explain each environment's `backend.tf` (7.4); and spot-vs-on-demand plus mandatory cost tags explain the two decisions that make this specifically a *GPU training* module, not a generic compute module (7.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.6-quiz.md`](../../assessments/quizzes/week-07/session-7.6-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.6-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Design, at a high level, a reusable Terraform module for provisioning GPU training capacity for multiple teams. What belongs in the module's variable interface, what belongs hardcoded as a convention, and how would you enforce a mandatory cost-tagging policy so it can't be skipped by accident?"*
2. *"Two call sites of the same module each look individually correct, but one has a typo'd enum value and the other omits a required argument entirely. Why would a real `terraform plan` catch both of these loudly, and what does that imply about when you'd actually need a custom validation script instead of just trusting Terraform's own error messages?"*
3. *"Explain how you'd structure remote state and locking across two environments calling the same module, so that a mistake in one environment's `apply` can never touch the other's state."*
4. *"Why should `capacity_type` (spot vs. on-demand) be a variable a caller sets explicitly, with a safe default, rather than something the module decides on its own or leaves to a caller's discretion with no guardrails?"*
5. *"A teammate says a Terraform module is 'done' because it applies cleanly in their own test environment. What would you check before agreeing, specifically for a module meant to be called by multiple teams with a mandatory tagging policy attached?"*

The full Week 7 written exam, covering all six sessions, is in [`assessments/written-exams/week-07-exam.md`](../../assessments/written-exams/week-07-exam.md).

---

## Core path — guided activity

Build the full module-and-call-site set described in Part 1 — `modules/gpu-training-pool`'s three files, both `envs/*/main.tf` call sites, and both `envs/*/backend.tf` configs — then find and fix the two intentional bugs shipped in this session's exercise (an invalid `capacity_type` value and a missing required `cost_center` argument), and confirm the included `validate_module_usage.py` script passes every check once both are fixed. Full starter structure: [`codebase/exercises/week-07/session-7.6/`](../../codebase/exercises/week-07/session-7.6/).

## Pro path — extended challenge

Extend `validate_module_usage.py` with one additional, genuinely useful check of your own design — for instance, flagging a `team_name` that doesn't match a naming convention a downstream cost dashboard would expect, or flagging two environments that accidentally share the exact same `backend.tf` state key. Then write a short paragraph, from a platform-team lead's seat, on which of this script's checks you'd actually want wired into a real CI pipeline as a merge-blocking gate before any module call site reaches a shared Terraform project, versus which stay advisory-only — the same required-vs-informational line Sessions 1.6 through 6.6 have each raised, now applied to reusable, multi-environment Terraform.

## What's next

**Week 7's written exam** covers all six sessions — why Infrastructure as Code exists, Terraform's core mechanics, modules and reuse, state management at scale, provisioning GPU clusters with cost-aware tagging, and this session's synthesis build. Week 8 picks up with Continuous Delivery and GitOps — deployment strategies, GitOps principles, and ArgoCD/Flux in practice — building directly on the assumption that infrastructure is now something you declare, version, and validate as code, not something applied by hand and trusted to stay correct.
