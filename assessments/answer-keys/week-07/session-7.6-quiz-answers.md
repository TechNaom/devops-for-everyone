# Session 7.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Drift is exactly the gap between what's declared in `.tf` files and what's actually running, and `terraform plan` exists specifically to surface that gap so a human can decide what to do about it — reconcile the real infrastructure back to match the declaration, or update the declaration to match an intentional out-of-band change. `plan` never applies anything by itself. A, C, and D are all false: locking is a separate mechanism about concurrent `apply` operations, drift is an expected, ordinary condition Terraform is designed to detect (not a bug), and this scenario has nothing to do with module versioning.

---

**2. Grading guidance — look for:**

- `team_name`, `cost_center`, and `environment` have **no sane universal default** because each one is inherently caller-specific information nobody else can guess correctly on the caller's behalf — there is no "default team," no "default cost center," and no "default environment" that would be correct for the *next* team that calls this module. Forcing an explicit choice here is the point: these three values feed the module's mandatory cost-attribution tags, and a default would silently produce an incorrectly-tagged (or untraceable) resource for any caller who forgot to think about it.
- `capacity_type` genuinely has a sane universal default: `"on-demand"` is the safe, non-preemptible choice that's correct for the overwhelming majority of callers who haven't specifically evaluated whether their workload can tolerate a spot preemption. A caller who *does* want the cheaper, preemptible option has to opt in explicitly by setting `capacity_type = "spot"`.
- Full credit requires naming both halves of the contrast: no-sane-default (required) vs. sane-default (optional with a safe fallback), tied to *why* each specific variable falls on its side of that line — not just restating which variables are required.

---

**3. Answer:**

If both `backend.tf` files used the same state key, dev and prod would not just share a bucket and lock table (fine, and intended) — they would share the exact same *state file*, meaning Terraform would believe dev's and prod's resources were part of one single environment's infrastructure. Concretely: if someone runs `apply` against dev while someone else is mid-`apply` against prod, the *lock* (scoped to the shared key) would correctly block the second `apply` from starting — so at least no concurrent-write corruption happens — but the deeper problem is worse than a locking collision: prod's `apply` would now be diffing its plan against a state file that also contains dev's resources, meaning a dev-only change could show up as a "drift" Terraform tries to reconcile against prod-declared resources, or a resource created for dev could get reported as unmanaged/orphaned from prod's perspective. The state key is what actually separates "two independent Terraform-managed worlds sharing infrastructure for convenience" from "one Terraform-managed world with prod and dev's resources tangled together" — the shared bucket/lock table is a shared *service*, but the state key is the actual environment boundary.

Grading guidance: full credit requires identifying that a shared key means a shared *state file* (not just a locking collision), and describing the resulting cross-environment confusion/blast-radius risk, not just "they'd conflict."

---

**4. Answer: C**

`capacity_type` defaults to the safer, more expensive `"on-demand"` specifically so that opting into spot's real preemption risk requires a deliberate, explicit choice by the caller — never something a caller is silently opted into just because it's cheaper. This mirrors Session 7.3's sane-default philosophy generally (a default should be correct for the overwhelming majority of callers) applied to a cost/reliability trade-off specifically: the module's author doesn't get to unilaterally decide a caller's workload can tolerate interruption. A is false (spot vs. on-demand cost depends on the workload's tolerance for interruption, not a blanket rule), B is false (spot instances remain a standard, widely supported offering), and D is false (Terraform providers routinely support a capacity/lifecycle attribute for exactly this).

---

**5. Grading guidance — look for:**

- The core point: a written policy ("please tag your pools") depends entirely on every engineer, every time, remembering and correctly following it — it has no mechanism that actually stops an incorrect or incomplete call site from being applied. A required-variable-plus-validation-rule approach makes the correct behavior the *only* behavior a call site can have and still be accepted: a call site that omits `cost_center` isn't "a policy violation someone should catch in review," it's a call site with a missing required argument, structurally.
- This session's own two bugs make the point concretely: the exercise version of `envs/prod/main.tf` reads as five clean, well-formatted argument lines — nothing about *reading* the file signals it's missing `cost_center`, which is exactly the kind of mistake a policy-memo-and-code-review approach is prone to missing (an absence is invisible on a skim). Requiring the variable, with no default, is what turns that same omission into something a `terraform plan` (or, here, `validate_module_usage.py`, standing in for one) rejects mechanically, every time, regardless of whether a reviewer happened to notice.
- Similarly, `capacity_type = "spot-instance"` reads as plausible on a skim (it clearly *means* spot) — a policy memo saying "use spot or on-demand" wouldn't catch this typo any more reliably than a human reviewer would; the module's own `validation` block (or the Python script standing in for a real `terraform plan`) catches it regardless of whether anyone happened to read closely.

Full credit requires connecting "a policy memo depends on humans noticing" to "a validation rule/required variable makes the correct shape the only shape that's accepted," using at least one of the session's own two bugs as a concrete illustration.

---

**6. Grading guidance**

- **Why this session still needs a Python validator despite both bugs being ones a real `terraform plan` would catch loudly:** the constraint is environmental, not conceptual — there is no real `terraform` binary, no real cloud provider plugin, and no reachable backend in this exercise's environment at all, so there is nothing to actually *run* `terraform plan` against. `validate_module_usage.py` exists to reconstruct, structurally and offline, the exact checks a real `terraform plan` would perform automatically if one were available — not because the checks are somehow different or harder, but because the tool that would normally perform them for free isn't present here.
- **The contrast with Session 6.6:** the NetworkPolicy-selector typo and the GPU-quota overrun in that session's manifest set are silent bugs on a *real, live* Kubernetes cluster — `kubectl apply` succeeds, reports no error, and neither bug is visible without a separate, deliberate cross-object check (comparing a selector against real Pod labels, summing GPU requests across a namespace). Those bugs require a validator (or a human doing the same mechanical cross-referencing) *even when the real tool is fully available and working correctly*, because `kubectl apply`'s success criteria simply don't include those relationships.
- **The actual difference:** this session's bugs are ones the real tool (`terraform plan`) *would* catch, if it were available — the validator is standing in for a missing tool. Session 6.6's bugs are ones the real tool (`kubectl apply`) does *not* catch, even when fully available and working exactly as designed — the validator is covering a real, permanent gap in what that tool checks at all.

Full credit requires clearly separating "the tool is unavailable here" (this session) from "the tool is available but doesn't check this relationship" (Session 6.6) as the actual distinction, not just restating that both need a script.
