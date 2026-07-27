# Session 7.3: Modules & Reusable Infrastructure

**Week:** 7 — Infrastructure as Code
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 7.2 taught you the three ingredients of Terraform: providers, resources, and state. That's enough to provision a single environment once. It is not enough to run infrastructure for a real team, because a real team doesn't provision one environment once — it provisions "prod" and "staging" and "dev" and three more feature environments next quarter, and every one of those needs the *same* VPC shape, the *same* tagging policy, the *same* GPU node pool pattern, with only a handful of things genuinely different between them. Session 7.2's raw resource blocks give you no way to say "this exact bundle of resources, parameterized, reused" — and the moment a team's answer to "reuse" becomes "copy the `.tf` files into a new folder and change a few values," that team has quietly signed up for a maintenance problem it usually doesn't notice until it's expensive.

This chapter is about **modules**: Terraform's actual mechanism for reusable, parameterized infrastructure. A module is not a new concept bolted onto Terraform — it's the same resource blocks you already know, wrapped with a declared interface (inputs in, outputs out) so they can be called from multiple places without being retyped. Understanding modules well is the difference between "I can write a Terraform file" and "I can build infrastructure a team can actually share" — and for this program specifically, the concrete example this chapter builds around, a `gpu-node-pool` module, is exactly the kind of reusable building block a real AI platform team leans on so that provisioning GPU capacity isn't reinvented, slightly differently and slightly wrong, by every team that needs one.

---

## Part 1: What a Terraform Module Actually Is

### The function analogy, taken seriously

The cleanest mental model for a Terraform module is a **function** in a general-purpose programming language. A function takes parameters, does some work, and returns values — and critically, the code calling the function doesn't need to know *how* the function does its work, only what it needs to hand in and what it gets back. A Terraform module is exactly this shape: it takes **input variables**, declares some number of **resources** internally, and exposes **output values** — and a *root module* (the `.tf` files where you actually run `terraform apply`) calls it with a `module` block, the same way calling code invokes a function.

```hcl
# modules/gpu-node-pool/variables.tf — the module's declared inputs
variable "team_name" {
  type        = string
  description = "Owning team, used for tagging and naming"
}

variable "gpu_type" {
  type        = string
  description = "GPU SKU, e.g. \"a100\" or \"h100\""
}

variable "gpu_count" {
  type        = number
  description = "Number of GPU-attached nodes to provision"
}

# modules/gpu-node-pool/main.tf — the module's internal resources
resource "cloud_gpu_node_pool" "this" {
  name      = "${var.team_name}-${var.gpu_type}-pool"
  gpu_type  = var.gpu_type
  node_count = var.gpu_count
  tags = {
    team  = var.team_name
    owner = var.team_name
  }
}

# modules/gpu-node-pool/outputs.tf — the module's declared outputs
output "node_pool_id" {
  value = cloud_gpu_node_pool.this.id
}
```

```hcl
# environments/prod/main.tf — a root module CALLING the module
module "research_team_pool" {
  source    = "../../modules/gpu-node-pool"
  team_name = "research"
  gpu_type  = "a100"
  gpu_count = 4
}
```

Nothing here is a new Terraform primitive — `variable`, `resource`, and `output` blocks are exactly what Session 7.2 covered. The only new idea is the `module` block: a call site that instantiates the whole bundle with a specific set of inputs, the same file layout reused as many times as there are teams that need a GPU node pool.

### Why copy-pasted `.tf` files rot

Before modules exist as an option, or when a team skips them anyway, the default way to "reuse" Terraform is to copy a working `.tf` file from one environment's folder into another and hand-edit the values that differ. This looks harmless on day one and becomes a real liability by month three, for a specific, mechanical reason: **a copy is not a reference — it's a fork.** The moment `staging/main.tf` and `prod/main.tf` are two separate files with the same content, they have already started to drift, because nothing keeps them in sync. A month later, someone fixes a misconfigured security group rule in `prod` because that's the environment that had the incident — and `staging`, `dev`, and the three feature branches nobody remembers exist all silently keep the old, buggy rule, because the fix was applied to one copy of the code, not to a shared definition every environment actually depends on.

<!-- what-is: why this is worse than it sounds on day one -->
**What is... why "just copy the folder" feels fine at first and isn't?** Copy-paste infrastructure scales badly with exactly the variable that matters most: number of environments and number of teams. Two near-identical folders are genuinely manageable by hand. Six folders across three environments and four teams, each with its own small, forgotten divergence, is not a folder structure anyone can audit by reading it — it's a set of undocumented differences nobody chose deliberately, discovered one incident at a time. A module fixes this by construction: every call site references the *same* underlying module source, so a fix applied to the module is available to every environment the next time it re-runs `terraform plan`, not silently absent from five of six copies.

### Core takeaway

A Terraform module is a reusable, parameterized bundle of resources — the same building blocks Session 7.2 taught you, given a declared interface (inputs, outputs) so they can be instantiated repeatedly from different call sites instead of copy-pasted. Copy-pasted `.tf` files aren't a lesser version of reuse — they're a fork with no mechanism keeping the copies in sync, which is exactly the class of problem modules exist to prevent.

---

## Part 2: Designing Good Module Interfaces

### The real design question: what's a variable, and what's a convention?

Writing a module that technically works is easy — wrap some resources in a folder, expose every value anyone could conceivably want to change as a `variable`, and call it done. This is also how a module ends up with 40 optional variables, most of which nobody calling the module has ever set, half of which nobody remembers the purpose of six months later, and a handful of which interact with each other in ways the module's own README doesn't fully explain. A module with 40 knobs isn't more flexible than a module with 6 — it's *harder to use correctly*, because every caller now has to understand 40 things to be confident they configured it right, and the module's own maintainers have to reason about every combination of those 40 things when they change anything internally.

The actual design skill is deciding, for every value inside the module, whether it should be:

- **An input variable** — because different call sites genuinely, legitimately need different values, and getting it wrong has real consequences (a team's GPU count, its priority class, which team owns the resources for tagging).
- **A hardcoded convention** — because the "right" answer is the same for every call site, and exposing it as a variable would only invite inconsistency the module exists to prevent (a fixed tagging schema's *key names*, a fixed naming pattern, a security group rule every node pool should have regardless of who's calling the module).

<!-- what-is: the failure mode of getting this backwards -->
**What is... what happens when this judgment call goes wrong in each direction?** Turning something into a variable that should have been a hardcoded convention re-introduces the exact inconsistency modules exist to prevent — if `tag_key_for_owner` is a variable, one team calls it with `"owner"`, another with `"team_owner"`, and now cost-attribution tooling reading tags across the fleet has to handle both, which is precisely the copy-paste-era drift problem, just moved one level up into "inconsistent module usage" instead of "inconsistent files." Going the other direction — hardcoding something that genuinely needs to vary, like GPU type — forces every team that needs a different GPU SKU to either fork the module (right back to Part 1's problem) or petition the module's maintainer for a change, which is its own kind of bottleneck.

### Sane defaults reduce the interface without removing flexibility

The tool that keeps a necessary variable from turning into cognitive overhead is a **sane default**: declare the variable, so a call site *can* override it, but give it a default value that's correct for the overwhelming majority of callers, so most call sites don't have to think about it at all.

```hcl
variable "priority_class" {
  type        = string
  description = "Kubernetes priority class for workloads on this pool"
  default     = "standard"
}

variable "enable_autoscaling" {
  type        = bool
  description = "Whether the node pool participates in cluster autoscaling"
  default     = true
}
```

A caller who needs a `research` team's pool to run at `high` priority sets `priority_class = "high"` explicitly; every other caller gets `"standard"` for free, without ever having to know the variable exists until the day they actually need to override it. This is the concrete difference between "a module with 6 variables that's genuinely easy to call correctly" and "a module with 6 *required* variables that's exhausting to call at all" — required variables should be reserved for values with no sane universal default, where forcing the caller to make an explicit choice is the point (a team name has no sane default; a priority class usually does).

### Validation rules catch mistakes at plan time, not at 2am

A well-designed module's interface doesn't just declare types — it constrains the values a caller is allowed to pass, so a typo or an unsupported combination fails immediately at `terraform plan`, not somewhere downstream in a provider error or, worse, a runtime failure discovered by an on-call engineer.

```hcl
variable "gpu_type" {
  type = string
  validation {
    condition     = contains(["a100", "h100", "l4"], var.gpu_type)
    error_message = "gpu_type must be one of: a100, h100, l4."
  }
}
```

### Core takeaway

A good module interface is a deliberate, small set of variables: things that genuinely need to vary by call site become variables (with sane defaults where a universal default exists), and things that should be consistent everywhere become hardcoded conventions inside the module, not knobs a caller can accidentally set inconsistently. A 40-variable module isn't flexible — it's an interface nobody, including its own maintainer, can hold in their head.

---

## Part 3: Versioning Modules

### Why an unpinned module source is a live wire into your infrastructure

A module's `source` argument almost always points somewhere outside the calling file — a local relative path during early development, but in any real shared setup, a Git repository, a Terraform Registry entry, or an internal module registry. The moment a module lives in its own repository with its own commit history, a genuinely new question appears: when a caller writes `module "gpu_pool" { source = "git::https://.../modules/gpu-node-pool.git" }` with no further qualifier, which version of that module do they actually get?

The honest answer, with no pin at all, is **whatever the latest commit on the default branch happens to be at the moment `terraform init` runs** — which means the module's own maintainer pushing an unrelated change today can silently alter what every downstream caller gets the next time they run `init`, with zero warning and zero opportunity to review the change before it lands in their own plan.

### Pinning to a tag or semver range

The fix is the same one Session 7.2's provider-version discipline already taught you in miniature, applied to modules: **pin the module source to a specific, immutable reference** — a Git tag, a commit SHA, or (on the Terraform Registry) a semantic-version constraint — so a downstream consumer only gets a new version of the module when *they* deliberately choose to bump the pin, not whenever the module's upstream happens to change.

```hcl
module "gpu_pool" {
  source  = "git::https://github.com/our-org/tf-modules.git//gpu-node-pool?ref=v1.4.0"
  team_name = "research"
  gpu_type  = "a100"
  gpu_count = 4
}
```

```hcl
# Terraform Registry module, pinned with a semver constraint
module "gpu_pool" {
  source  = "our-org/gpu-node-pool/cloud"
  version = "~> 1.4"
  team_name = "research"
  gpu_type  = "a100"
  gpu_count = 4
}
```

<!-- what-is: what actually goes wrong without a pin -->
**What is... a concrete failure this actually causes?** A module's maintainer adds a new required variable in the module's `main` branch to support a feature one team needs, with no version bump and no tag. Every other team's next `terraform init` (a CI pipeline re-running nightly, say) now silently pulls that change, `terraform plan` fails on every one of their environments with "no value for required variable," and the team debugging it has no idea a completely unrelated change to shared module code is the cause — because from their side, they changed nothing. Pinning to `v1.4.0` (or a commit SHA) means that team's plans stay green until *they* decide to bump the pin and review exactly what changed in the new version, on their own schedule.

### Core takeaway

An unpinned module source ties every downstream consumer's infrastructure to whatever the module's upstream happens to contain at `init` time — an invisible, unreviewed dependency. Pinning the module `source` to a git tag, commit SHA, or semver constraint is the mechanism that turns "a module changed underneath me with no warning" into "I chose to adopt this new module version, on my own schedule, after reviewing what changed."

---

## Part 4: A Concrete AI-Infrastructure Example — and the Cost of the Abstraction

### The `gpu-node-pool` module, end to end

Put Parts 1–3 together against the problem this program actually cares about: an organization running AI workloads has several teams — research, fine-tuning, batch-inference — and every one of them, at some point, needs a GPU node pool. Without a shared module, each team's infrastructure engineer writes their own `.tf` files for this, and because nobody coordinated, the result is *four subtly different implementations* of "a GPU node pool": different tag keys (`team` vs. `owner` vs. no tags at all — directly breaking the cost-attribution tooling Week 11 covers), different naming conventions that make the cloud console unreadable across teams, one team that remembered to set a `priority_class` and three that didn't, and quota requests handled ad hoc, if at all, per team.

A well-designed `gpu-node-pool` module fixes this by construction, not by policy memo asking everyone to be consistent:

```hcl
module "research_pool" {
  source         = "git::https://github.com/our-org/tf-modules.git//gpu-node-pool?ref=v1.4.0"
  team_name      = "research"
  gpu_type       = "a100"
  gpu_count      = 4
  priority_class = "high"
}

module "finetuning_pool" {
  source    = "git::https://github.com/our-org/tf-modules.git//gpu-node-pool?ref=v1.4.0"
  team_name = "finetuning"
  gpu_type  = "h100"
  gpu_count = 2
  # priority_class not set -- gets the module's sane default of "standard"
}
```

Every team's node pool now gets identical tagging, identical naming, identical quota-request handling, and identical priority-class defaulting behavior — the *only* things that differ between teams are the things that genuinely should: team name, GPU type, count, and (when a team actually needs it) priority. This is Part 2's variable-vs-convention judgment call, made concrete: `team_name`/`gpu_type`/`gpu_count` are variables because they legitimately differ per caller; the tag *schema* and naming *pattern* are hardcoded inside the module because consistency there is the entire point.

### The honest trade-off: consistency bought with a leaky abstraction

None of this is free, and an architect should be able to say exactly what it costs, not just what it buys. The module gives every caller consistency and correctness by default — but it also means a team calling `module "gpu_pool" { ... }` cannot fully reason about what actually got provisioned without reading the module's own source, the same way a function caller who wants to understand a subtle bug sometimes has to step past the function signature and into its body. This is the classic **leaky abstraction** cost: the module hides implementation detail on purpose, which is exactly what makes it reusable — and exactly what makes debugging a problem *inside* the module (a misconfigured tag, an unexpected default, a validation rule rejecting a value a caller assumed would be fine) require someone to go find and read code that isn't in the file they're looking at.

<!-- what-is: how an architect manages this trade-off deliberately, not by accident -->
**What is... what actually mitigates the leaky-abstraction cost, concretely?** Three things, none of them exotic: a module's `variables.tf` should carry real `description` fields (not just a type) so a caller can understand an input without opening `main.tf`; `outputs.tf` should expose enough (the node pool ID, its actual tags, its actual name) that a caller can verify what got created without needing to read the module's resource blocks directly; and the module itself should stay small and single-purpose rather than growing into an all-things-GPU module that also handles storage, networking, and IAM — a module that does one clearly-named thing is far easier to read end-to-end when something does go wrong than one that quietly does five things behind a single `module` block.

### Core takeaway

A shared `gpu-node-pool` module turns "every team hand-rolls slightly-different GPU provisioning code" into "every team calls the same well-designed interface and gets consistent, tagged, quota-aware infrastructure by construction" — the same reuse-and-consistency win Parts 1–3 argued for, now concrete and AI-specific. That consistency has a real cost: a module is a leaky abstraction, and debugging what it actually does sometimes requires reading its internals, not just its interface — a cost an architect manages deliberately (good descriptions, useful outputs, small single-purpose modules), not one that disappears just because the module works today.

---

## Points to Remember

- **A Terraform module is a reusable, parameterized bundle of resources** — the same `variable`/`resource`/`output` blocks Session 7.2 covered, wrapped with a declared interface so a `module` block can instantiate it repeatedly, the same way calling code invokes a function.
- **Copy-pasted `.tf` files are a fork, not a reference** — a fix applied to one environment's copy doesn't propagate to any of the others, and drift between "prod" and "staging" accumulates silently, one undocumented divergence at a time.
- **Designing a good module interface is a judgment call, not a checklist**: values that genuinely differ per call site become variables (with sane defaults where a universal default exists); values that should be consistent everywhere become hardcoded conventions inside the module. A 40-variable module is not more flexible — it's an interface nobody, including its maintainer, can hold in their head.
- **Pin a module's `source` to a git tag, commit SHA, or semver constraint** — an unpinned source means a downstream consumer silently gets whatever the module's upstream contains at `init` time, with no warning and no chance to review the change before it lands in their own plan.
- **A shared `gpu-node-pool` module** (team name, GPU type, count, priority class as inputs) turns four teams' subtly-different, ad hoc GPU provisioning code into one consistent, tagged, quota-aware interface everyone calls the same way — the concrete AI-infrastructure payoff of everything above.
- **Module abstraction has a real, honest cost**: it's a leaky abstraction, and debugging what a module actually provisions sometimes requires reading its internals, not just its interface — mitigated by real variable descriptions, useful outputs, and keeping each module small and single-purpose, not eliminated by any of those things.
- **The Core/Pro framing applies here too:** knowing what a module is and why copy-paste rots is Core-path fluency. Designing a real module's variable interface — types, required vs. optional, sane defaults, validation rules, and a written justification for every choice — is the Pro-path, architect-owned extension this session's project takes on directly.

---

## Quick Check: Fill in the Blanks

1. A Terraform module is best understood as a __________ — it takes input variables, does work internally, and exposes output values, the same way calling code invokes one in a general-purpose language.
2. Copy-pasted `.tf` files rot because a copy is a __________, not a reference — nothing keeps the copies in sync, so a fix applied to one environment's files doesn't propagate to the others.
3. A value that legitimately differs between every call site (like a team name) should be an input __________, while a value that should be consistent everywhere (like a tagging schema's key names) should be a hardcoded __________ inside the module.
4. Giving a variable a __________ value lets most callers ignore it entirely while still allowing the rare caller who needs to override it to do so explicitly.
5. Pinning a module's `source` to a git tag, commit SHA, or semver constraint prevents a downstream consumer from silently receiving __________ changes to the module the next time they run `terraform init`.
6. The cost of a well-designed, reusable module is that it's a __________ abstraction — debugging what it actually provisions sometimes requires reading its internals, not just its declared interface.

**Answers:** 1. function (a reusable, parameterized bundle of resources) — 2. fork — 3. variable; convention — 4. sane default (default) — 5. unreviewed (upstream) — 6. leaky

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.3-quiz.md`](../../assessments/quizzes/week-07/session-7.3-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.3-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain the function analogy for a Terraform module precisely — what plays the role of parameters, what plays the role of the function body, and what plays the role of the return value?"*
2. *"Why does copy-pasting `.tf` files across environments cause real problems in practice, and why doesn't 'just be disciplined about keeping the copies in sync' actually solve it?"*
3. *"How would you decide whether a given value inside a module should be an input variable or a hardcoded convention? Give a concrete example of getting this wrong in each direction."*
4. *"What actually goes wrong if a team calls a shared module with no version pin on its `source`, and how does pinning to a tag or semver constraint fix it?"*
5. *"A module abstracts away implementation detail on purpose — what does that cost you when something goes wrong inside it, and what would you actually do, as the module's designer, to reduce that cost?"*

---

## Core path — guided activity

**Module Interface Contract Checker.** You'll implement a small, stdlib-only Python program that checks a set of module "call sites" against a module's declared variable schema — flagging any call site missing a required variable, or passing a variable the module doesn't declare at all. This models exactly the kind of interface-contract validation a real module system (and `terraform plan` itself, in part) performs before anything is ever provisioned. Full instructions: [`codebase/exercises/week-07/session-7.3/`](../../codebase/exercises/week-07/session-7.3/).

## Pro path — extended challenge

**Design the `gpu-node-pool` Module's Full Variable Interface.** You'll design the complete variable interface for the `gpu-node-pool` module this chapter builds around — types, required-vs-optional status, sane defaults, and validation rules for every variable — plus 2–3 example call sites for different teams, and a written justification for exactly which knobs you exposed as variables versus which you hardcoded as conventions, and why. This is the concrete, architect-level version of Part 2 and Part 4's design judgment, applied to a real interface you build yourself.

## What's next

Session 7.4 — **State Management at Scale** — picks up directly from this chapter's module-call-site model and asks the next real question: once dozens of these `module` blocks are calling shared modules across several environments, where does all of the *state* describing what's actually been provisioned live, how is it locked so two people don't corrupt it by running `apply` at the same time, and what does a sane multi-environment state strategy actually look like.
