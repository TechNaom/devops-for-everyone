# Solution: `gpu-training-pool` — A Reusable Module With Mandatory Cost Tags

**Session 7.6 — Week 7 Lab: Mini Build Day**

This is the fully corrected reference module-and-call-site set. Compare it against
[`codebase/exercises/week-07/session-7.6/`](../../../exercises/week-07/session-7.6/)
to see exactly what the two shipped bugs were and how each is fixed here.

## What's fixed relative to the exercise version

1. **`envs/dev/main.tf`** — the exercise version sets `capacity_type =
   "spot-instance"`, which is not one of `modules/gpu-training-pool/
   variables.tf`'s two allowed values (`"spot"`, `"on-demand"`). On a real
   provider, the module's own `validation` block would reject this
   immediately at `terraform plan` time — this is a loud failure, not a
   silent one, but there's no real `terraform` binary in this exercise
   environment to produce that error, which is exactly why
   `validate_module_usage.py` exists: to reconstruct that same check,
   offline, by reading the `contains([...])` list straight out of
   `variables.tf`. Fixed here to `capacity_type = "spot"` — the correct
   choice for dev, where the research team's fast-iterating training jobs
   can tolerate a preemption.
2. **`envs/prod/main.tf`** — the exercise version omits `cost_center`
   entirely, a required variable (no `default` in `variables.tf`) that
   feeds the module's mandatory `CostCenter` cost-attribution tag. A real
   `terraform plan` would reject this immediately with "Missing required
   argument" — again a loud failure a real Terraform run would catch on
   its own, but exactly the case this exercise's Python validator has to
   catch instead, with no real binary available. Fixed here by adding
   `cost_center = "CC-5502"`, a valid finance cost-center code matching
   the module's required `"CC-####"` format.

## No real `terraform` binary required

Every file here is validated the same way as the exercise version:
structurally correct Terraform HCL, reasoned about, and checked with
`validate_module_usage.py` — not claimed as tested against a real
`terraform init`/`plan`/`apply`. See the exercise README's "CRITICAL"
section for the full explanation of what that does and doesn't mean in
practice, and why both of this session's bugs are ones a real Terraform
run would actually catch loudly on its own — the Python validator's job
here is to do that same job in an environment with no real binary to run.

## Running the validator

```
python validate_module_usage.py .
```

Expect 6 `PASS` lines and exit code `0`.
