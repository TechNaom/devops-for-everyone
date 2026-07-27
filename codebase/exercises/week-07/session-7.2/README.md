# Exercise: Fix the Missing Argument and Read the Plan Diff

`main.tf` declares a single `aws_instance.gpu_trainer` resource for a GPU
training node, but it's buggy in two ways: a required argument is missing
entirely, and a value is hardcoded that should be reading from a variable
instead. Your job: find both bugs using the same reasoning this session's
lesson walked through — which arguments does `aws_instance` actually
require, and which values should be inputs rather than baked in? — and fix
them.

**A note on tooling for this exercise:** there is no real `terraform` binary
available in this exercise environment. `plan_diff.py`, included here, is a
deliberately narrow, exercise-specific script that structurally parses
`main.tf` and `variables.tf` with regular expressions (not a general HCL
parser) and simulates a `terraform plan`-style diff against `state.json` — a
hand-written stand-in for what `terraform show -json` would report from a
prior apply. It doesn't call Terraform or any cloud API; it's a stand-in for
the reasoning `plan` does, not the real tool.

## Files

- `main.tf` — the buggy resource block (this is what you'll fix, along with
  `variables.tf`)
- `variables.tf` — buggy: missing a variable `main.tf` references
- `outputs.tf` — correct, don't edit
- `state.json` — a stand-in for Terraform's recorded prior state; don't edit
- `plan_diff.py` — the structural-validation-and-diff script; run it before
  and after your fix
- `solution/main.tf`, `solution/variables.tf` — the fixed versions of just
  the two buggy files, for a quick side-by-side check

## Task 1 — Read all three `.tf` files before touching anything

Look at `main.tf`'s `aws_instance.gpu_trainer` block. A real AWS provider
requires both `ami` and `instance_type` for this resource type — which one
is missing, and which one is present but hardcoded instead of reading from
a variable?

Look at `variables.tf`. Does it declare every variable `main.tf` actually
references?

## Task 2 — Run the structural validator

```sh
python plan_diff.py main.tf variables.tf state.json
```

Against the buggy files, this should fail immediately with something like:

```
ERROR: aws_instance.gpu_trainer is missing required argument(s): ami
```

That's the same failure a real `terraform plan` or `terraform validate`
would surface — a required argument with no value anywhere in the
configuration — just caught by a narrow regex parser instead of Terraform's
real HCL parser.

## Task 3 — Fix `variables.tf` first

Add the missing `ami` variable. Think carefully about whether it should
have a default value — the lesson's Part 5 covers exactly this question for
this exact variable, and the reasoning transfers directly.

## Task 4 — Fix `main.tf`

Set the missing argument from the variable you just declared, and replace
the hardcoded `instance_type` literal with a reference to `var.instance_type`
instead. Re-run the validator:

```sh
python plan_diff.py main.tf variables.tf state.json
```

You should now see a simulated plan diff instead of an error — read it
carefully. `state.json` records a prior instance with `instance_type =
"t3.micro"`; once your fix resolves `var.instance_type`'s default
(`g4dn.xlarge`), notice which diff marker the script uses for that specific
change, and why.

## Task 5 — Debug the reasoning

The diff from Task 4 marks the `instance_type` change with `-/+`, not `~`.
Explain, in your own words, why an EC2 instance's `instance_type` can't be
changed in place through the AWS API, and why it matters that this shows up
as a destroy-and-recreate in `plan` output *before* anyone runs `apply`
against a real, possibly running GPU instance — not just as a report after
the fact.

## Checking your work

Compare your fixed `main.tf` and `variables.tf`, and your Task 5 answer,
against
[`../../../solutions/week-07/session-7.2/README.md`](../../../solutions/week-07/session-7.2/README.md),
once you've made a genuine attempt. `solution/main.tf` and
`solution/variables.tf` in this folder give you the fixed files directly if
you just want to check syntax quickly.
