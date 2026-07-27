# Solution: Fix the Missing Argument and Read the Plan Diff

## The bugs

`main.tf` (the exercise's original, buggy version) declared
`aws_instance.gpu_trainer` with a hardcoded `instance_type` and no `ami`
argument at all:

```hcl
resource "aws_instance" "gpu_trainer" {
  instance_type = "g4dn.xlarge"     # hardcoded -- should read var.instance_type

  tags = {
    Name = "gpu-training-node"
  }
}
# ami is missing entirely -- a required argument for aws_instance
```

And `variables.tf` never declared an `ami` variable at all, even though
`main.tf` needed one.

## What `plan_diff.py` shows against the buggy files

```
== Structural validation (no real terraform binary available) ==
ERROR: aws_instance.gpu_trainer is missing required argument(s): ami
Fix main.tf (and variables.tf, if the argument should come from a variable) before continuing.
```

This is the structural-validation stage catching the missing argument before
it ever gets to the diff stage — the equivalent of a real `terraform plan`
failing immediately with `Error: Missing required argument`.

## The fix

Two changes, mirroring the two bugs:

1. **`variables.tf`** — add an `ami` variable, **deliberately with no
   default**. An AMI ID is genuinely region- and environment-specific (an ID
   valid in `us-east-1` is frequently invalid, or points at a different
   image entirely, in `us-west-2`); forcing an explicit value means a
   stale-or-wrong AMI gets caught the moment someone runs `plan`, not
   silently deployed because a convenient-looking default happened to
   resolve.
2. **`main.tf`** — set `ami = var.ami` (the missing required argument, now
   sourced from a variable instead of continuing to omit it), and change
   `instance_type = "g4dn.xlarge"` to `instance_type = var.instance_type`
   so the value is no longer hardcoded and can be overridden per
   environment.

See `main.tf` and `variables.tf` in this solutions folder for the fully
corrected files.

## What `plan_diff.py` shows against the fixed files

```
$ python plan_diff.py main.tf variables.tf state.json
== Structural validation (no real terraform binary available) ==
OK: all required arguments (ami, instance_type) are present.
NOTE: ami reference a variable with no default -- a value must be supplied via -var or a .tfvars file. Treating as 'unknown' for this diff.

== Simulated plan diff (main.tf vs. state.json) ==
  + Name = "gpu-training-node" (new)
  ? ami = (unknown -- no default and no value supplied)
  -/+ instance_type = "t3.micro" -> "g4dn.xlarge" # forces replacement

Plan: 1 to add/replace (forces destroy + recreate), 0 to change in place, 0 unchanged.
```

Two things worth reading carefully in that output, because they're exactly
the concepts this session's lesson covers:

- **`ami` shows up as `?` (unknown), not as an error.** Once the required
  argument is *present* (fixed), the script correctly recognizes that a
  variable with no default still needs a value supplied at `plan`/`apply`
  time (`-var="ami=ami-..."` or a `.tfvars` file) — this is the deliberate
  design from Part 5 of the lesson working as intended, not a leftover bug.
- **`instance_type` shows `-/+ ... # forces replacement`.** `state.json`
  (a stand-in for what a real `terraform show -json` would report) records
  the instance as currently `t3.micro` from a prior apply; the fixed
  config now resolves `var.instance_type`'s default, `g4dn.xlarge`. Since
  an EC2 instance's `instance_type` can't be changed in place through the
  AWS API, this is a genuine destroy-and-recreate — precisely the kind of
  change `plan`'s `-/+` marker exists to surface *before* anyone runs
  `apply` against a real, possibly in-use GPU instance.

## Verifying these files

There is no real `terraform` binary available in this environment, so these
files were not run through `terraform init`/`plan`/`validate`. Instead:

- Both `.tf` files were checked by hand against the HCL syntax `plan_diff.py`
  expects (matching `provider`/`resource`/`variable` block shapes) and by
  running `plan_diff.py` itself against them, shown above.
- `plan_diff.py` was checked with `python -m py_compile plan_diff.py`
  (compiles cleanly) and actually executed against both the buggy and fixed
  `main.tf`/`variables.tf` pairs to confirm it correctly flags the missing
  argument in the buggy version and clears once fixed.
- `state.json` was checked with
  `python -c "import json; json.load(open('state.json'))"` to confirm it's
  valid JSON.

If you do have a real Terraform CLI and AWS credentials available, running
`terraform init && terraform plan` against these files (after supplying a
real `-var="ami=..."`) is the best way to see the live-tool version of the
same diff described above.
