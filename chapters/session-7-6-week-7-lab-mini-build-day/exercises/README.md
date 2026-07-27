# Exercise: `gpu-training-pool` — A Reusable Module With Mandatory Cost Tags

**Session 7.6 — Week 7 Lab: Mini Build Day**
**Format:** Read-and-reason (no live cloud/Terraform required) — ~45–60 minutes
**Files provided here:** `modules/gpu-training-pool/variables.tf`, `modules/gpu-training-pool/main.tf`, `modules/gpu-training-pool/outputs.tf`, `envs/dev/main.tf`, `envs/dev/backend.tf`, `envs/prod/main.tf`, `envs/prod/backend.tf`, `validate_module_usage.py`

---

## Why this exercise

Every prior exercise this week tested one Infrastructure-as-Code concern in isolation: drift and the plan/apply cycle (7.1), providers/resources/state (7.2), a module's variable interface contract (7.3), and state locking (7.4). Today's build is the synthesis — one small, parameterized `gpu-training-pool` module, called from two real environments, with a mandatory cost-attribution tagging policy enforced by a variable validation rule, and a remote-state-with-locking backend config for each environment. It's the same shape a real AI platform team actually reviews before a GPU pool gets provisioned: not five disconnected concepts, one coherent module-plus-call-sites design.

There's no `project/` folder for this session — this module-and-call-site set *is* the week's capstone, in the same spirit as Session 6.6's manifest-set lab one week ago, and Session 5.6's, 4.6's, and 3.6's lab days before that.

## CRITICAL: there is no real `terraform` binary in this environment

Every `.tf` file here is designed to be **structurally valid, semantically correct Terraform HCL** — reasoned about, and checked with the included `validate_module_usage.py` script — rather than claimed as tested against a real `terraform init`/`plan`/`apply`. There is no cloud provider plugin, no reachable S3 bucket or DynamoDB table, and no `cloud_gpu_node_pool` resource type actually implemented anywhere. `validate_module_usage.py` exists specifically to do the job a real `terraform plan` would otherwise do — catching a missing required variable, a value that fails a `validation` block, or an unsupported argument — entirely offline, by structurally parsing these `.tf` files with regular expressions. Read its own docstring for exactly how narrow that parser is (it is **not** a general HCL parser, and would not survive a real module with nested blocks, `for_each`, or expressions referencing other variables). If you have real Terraform and a real cloud account available, you're welcome to adapt these files and actually run them — but validating this exercise does not require that, and nothing here should be read as a claim that it was live-tested against a real provider.

## What you're building

One `gpu-training-pool` module, called from two environments:

- **`modules/gpu-training-pool/variables.tf`** — the module's declared interface: `team_name`, `cost_center`, and `environment` (each required, each feeding one of the module's mandatory cost-attribution tags), `gpu_type` and `instance_count` (required, no sane universal default), `capacity_type` (optional, defaults to the safer `"on-demand"`), and `extra_tags` (optional, with a validation rule that blocks a caller from overwriting the mandatory tag keys).
- **`modules/gpu-training-pool/main.tf`** — the module's internals: a naming convention, the mandatory-tags `locals` block built from `team_name`/`cost_center`/`environment`, merged with any `extra_tags`, and one `cloud_gpu_node_pool` resource.
- **`modules/gpu-training-pool/outputs.tf`** — the module's return values, including the fully resolved tag set so a caller can verify what actually got tagged without reading the module's internals.
- **`envs/dev/main.tf`** and **`envs/prod/main.tf`** — two call sites, demonstrating the exact reuse story Session 7.3 argued for: the same module, called twice, with different teams, GPU types, instance counts, and capacity types (dev uses `spot` for a fast-iterating research job; prod uses `on-demand` for a fine-tuning job that can't tolerate preemption).
- **`envs/dev/backend.tf`** and **`envs/prod/backend.tf`** — a documented remote-state-with-locking backend config per environment (Session 7.4's "separate state files per environment" strategy), each pointing at its own state `key` in a shared bucket and lock table.

**This module-and-call-site set, as shipped, has two real, intentional bugs in it.** They're not typos designed to be hard to spot — they're the exact two failure modes this week's lessons named as the ones that actually bite real teams: an invalid value the module's own validation rule should reject, and a missing mandatory cost-attribution variable. Your job is to find and fix both.

## The tasks

### Task 1 — Run the validator first, before reading anything

```
python validate_module_usage.py .
```

(run from inside this directory). Read its output closely — it should report **3 `FAIL` lines** (one of the two bugs surfaces under two different checks, on purpose — see Task 3). Don't fix anything yet: first, predict in your own words, from the printed messages alone, what's actually wrong with each call site and why a real `terraform plan` would (mostly) catch these immediately, while this script has to reconstruct that same judgment structurally, with no real Terraform binary to ask.

### Task 2 — Find and understand the `capacity_type` bug

Open `envs/dev/main.tf` and compare its `capacity_type` value against `modules/gpu-training-pool/variables.tf`'s `validation` block for that variable. Write down exactly what's different. This is Session 7.3's "a module's `validation` block constrains what a caller can pass" lesson, made concrete: a value that isn't in the allowed set would fail `terraform plan` immediately on a real provider — but there's no real provider here, so `validate_module_usage.py`'s job is to reconstruct that exact check, offline, by reading the same `contains([...])` list out of `variables.tf`.

### Task 3 — Find and understand the missing cost-attribution variable

Open `envs/prod/main.tf` and compare its full list of supplied arguments against every **required** variable in `modules/gpu-training-pool/variables.tf` (a required variable is one with no `default`). Notice which one is missing, and explain in your own words why this specific omission is exactly the failure Session 7.5's mandatory cost-tagging policy exists to prevent — a GPU pool provisioned with no way to trace its spend back to a real finance cost center. This is also why the bug shows up under **two** separate `FAIL` lines in the validator's output: once as a generic "required variable missing" check, and once under the dedicated "cost-attribution variables present" check — deliberately redundant, because untraceable GPU spend deserves its own named check, not just a generic missing-argument message buried in a longer list.

### Task 4 — Fix both bugs, then re-validate

Fix `envs/dev/main.tf`'s `capacity_type` so it's one of the module's two allowed values. Fix `envs/prod/main.tf` so it supplies a valid `cost_center` (matching the format `"CC-"` followed by 4 digits — see `variables.tf`'s validation rule). Don't touch `modules/gpu-training-pool/variables.tf`, `modules/gpu-training-pool/main.tf`, `modules/gpu-training-pool/outputs.tf`, `envs/dev/backend.tf`, or `envs/prod/backend.tf` — they're correct as shipped. Then run:

```
python validate_module_usage.py .
```

You should see **6 `PASS` lines** and exit code `0`.

## Debug the Reasoning

Suppose someone with a real Terraform setup ran `terraform plan` against these two call sites, unfixed. Unlike this week's earlier sessions' silent-failure bugs, **both of these bugs would actually be caught immediately** by a real `terraform plan` — a `validation` block failure and a missing required argument are both loud, blocking errors, not silent ones. So why does this session still need a Python validator at all, if a real Terraform run would catch both bugs anyway? Write a short answer connecting this back to the README's "CRITICAL" section above — what's actually missing from this exercise environment that makes a structural, offline check necessary here, when in a real team's workflow, `terraform plan` itself would normally be the thing doing this job?

## `genai-prompt-box` note

If you're working through this session's HTML exercise page, it includes a tailored prompt-box exercise for asking an AI assistant to design a module interface with mandatory cost-attribution tags baked in via a validation rule — worth doing after you've fixed both bugs by hand, to compare your own reasoning against what an assistant produces.

## What "done" looks like

- You can explain, in your own words, why a `capacity_type` typo and a missing `cost_center` argument are both loud, `terraform plan`-blocking errors on a real provider, and why this exercise still needs `validate_module_usage.py` to catch them anyway (no real Terraform binary here).
- `envs/dev/main.tf`'s `capacity_type` is exactly `"spot"` or `"on-demand"`.
- `envs/prod/main.tf` supplies a `cost_center` matching the `"CC-####"` format.
- `modules/gpu-training-pool/variables.tf`, `main.tf`, `outputs.tf`, and both `backend.tf` files are unchanged, and you can explain why `envs/dev` uses `spot` while `envs/prod` uses `on-demand` — a deliberate trade-off, not an oversight.
- `python validate_module_usage.py .` prints 6 `PASS` lines and exits `0`.

## Checking your work

Compare your fixed files against the worked reference in [`codebase/solutions/week-07/session-7.6/`](../../../solutions/week-07/session-7.6/), which includes the fully corrected module-and-call-site set plus the same `validate_module_usage.py`, confirmed passing.

## Pro path

See this session's Pro path challenge in the chapter itself: extend `validate_module_usage.py` with one additional, genuinely useful check of your own design — for instance, flagging a call site whose `team_name` doesn't match the naming convention any downstream cost dashboard would expect, or flagging two environments that accidentally share the exact same `backend.tf` state `key`.
