# Solution: A GPU Training Environment

## The finished configuration

`main.tf`, `variables.tf`, and `outputs.tf` in this folder are the completed
version of the project template — a dedicated VPC, subnet, security group,
one GPU compute instance, and one versioned S3 bucket, with the
Availability Zone looked up rather than hardcoded. Below is the full
reasoning for the four questions `scenario.md` asks.

## Question 1 — Which pieces are resources, and which are data?

Everything this configuration is actually responsible for creating and
destroying is a `resource`: the VPC, the subnet, the security group, the
GPU instance, the S3 bucket, and its versioning configuration. This
configuration owns all of their lifecycles — `terraform destroy` should
tear down every one of them, and that's correct, because nothing else
depends on them existing outside this configuration's own control.

The Availability Zone lookup is the one genuine `data` source here:

```hcl
data "aws_availability_zones" "available" {
  state = "available"
}
```

Applying the same ownership question the lesson uses — does this
configuration get to decide whether the thing lives or dies? — the answer
for an Availability Zone is a hard no. AZs are a fact about the region AWS
defines; no Terraform configuration creates or destroys one, no matter how
it's declared. Declaring it as a `data` source is the only thing that's
even semantically valid, and it buys a real, concrete benefit: the subnet's
`availability_zone` argument reads `data.aws_availability_zones.available.names[0]`
instead of a hardcoded string like `"us-east-1a"`, which means this exact
configuration can be re-applied against `us-west-2` or `eu-west-1` without
anyone having to go find and hardcode that region's AZ naming scheme first.

## Question 2 — Which variables should have no default?

Walking through every declared variable individually:

- **`region`, `vpc_cidr`, `subnet_cidr`, `instance_type`, `environment`** —
  all have sensible defaults. They're likely to differ between
  environments, but a reasonable, safe starting point exists for each, and
  nothing catastrophic happens if someone applies with the default by
  mistake.
- **`ami`** — deliberately **no default**, for the reason covered in this
  session's lesson: an AMI ID is genuinely region- and environment-specific,
  and forcing an explicit value catches a stale-or-wrong AMI at `plan` time
  instead of silently deploying a technically-valid-but-wrong default.
- **`admin_ssh_cidr`** — deliberately **no default**, and for a sharper
  reason than the AMI: a *convenient* default here (something that "just
  works" so nobody has to think about it) would almost certainly be
  something wide, like `0.0.0.0/0` — SSH open to the entire internet. There
  is no safe default for this variable; forcing an explicit value means
  whoever runs `apply` has to consciously type in who gets access, rather
  than inheriting an insecure default nobody consciously chose.
- **`bucket_name`** — deliberately **no default**, for a purely mechanical
  reason rather than a safety one: S3 bucket names are unique across *all*
  of AWS, not just one account, so no hardcoded default could ever
  correctly apply to more than one bucket ever created with this
  configuration.

The pattern across all three "no default" variables is the same one the
lesson names explicitly: force an explicit value wherever a default would
either be wrong for a different environment (`ami`), actively unsafe
(`admin_ssh_cidr`), or mechanically impossible to reuse (`bucket_name`).
Default freely wherever the value is genuinely safe and reasonable
everywhere this configuration might be applied.

## Question 3 — What if the VPC were shared instead of dedicated?

If another team already managed the VPC this training environment should
live in, `aws_vpc.training` and `aws_subnet.training` would need to become
`data "aws_vpc" "training"` and `data "aws_subnet" "training"` blocks
instead — reading the existing network by tag or ID rather than declaring
it as something this configuration creates.

If that change *weren't* made — if the shared VPC stayed declared as a
`resource` in this configuration — two things go wrong, one immediate and
one delayed:

- **On `apply`**, Terraform would try to *create* a VPC that already
  exists. Depending on how the collision is detected, this either fails
  loudly (a duplicate CIDR conflict, or an AWS-side naming collision) or
  — worse — succeeds and creates a second, genuinely new VPC that happens
  to look like the shared one, silently doubling infrastructure nobody
  asked for.
- **On `terraform destroy`** (or removing the `aws_vpc` resource block and
  re-applying), Terraform would attempt to delete a VPC that every other
  team's infrastructure depends on — because as far as this configuration's
  state is concerned, it owns that VPC's lifecycle and destroying it is
  exactly what "no longer needed" means. This is the concrete version of
  the lesson's "what actually goes wrong if you use a resource block where
  a data source belongs" question: the failure isn't abstract, it's a real
  `destroy` run taking down infrastructure this configuration was never
  actually responsible for.

## Question 4 — Two engineers, no remote state, concurrent apply

This is a real limitation of everything this chapter covers, and the
project deliberately doesn't ask you to fix it, because the fix (remote
state with locking) is Session 7.4's entire subject, not this chapter's.

Concretely: with only a local `terraform.tfstate` file, each engineer's
`terraform apply` reads and writes *their own local copy* of the state
file — there is no shared, single source of truth, and nothing prevents
both `apply` runs from proceeding at the same time. If both engineers
change something in this configuration and apply within a few minutes of
each other, the most likely outcomes are:

- One engineer's changes get silently overwritten in the other's local
  state file the moment they run `apply` again, with no warning that
  someone else's changes existed.
- Both applies could genuinely race against the real AWS API for the same
  resources, producing inconsistent results depending on which API call
  wins — a corrupted or duplicated resource, or a resource one engineer
  believes exists that the other's state file has no record of at all.
- Even without an outright race, the two engineers' local state files
  diverge from each other and from reality in ways that make the *next*
  `plan` for either of them dishonest — exactly the "plan is only as
  trustworthy as the state file is accurate" problem the lesson names,
  just triggered by two people instead of one hand-edit.

The honest answer to "why doesn't this project ask you to fix it" is that
there isn't a good fix within the tools this chapter covers — a single
local state file structurally cannot support two people applying safely at
once, no matter how carefully either of them behaves. Remote state with
locking (a shared backend like S3 + DynamoDB, or Terraform Cloud) is what
actually solves this, and it's worth naming the problem precisely now so
Session 7.4's solution lands as "here's the fix for a problem I've already
felt," not as an abstract feature.

## Verifying these files

There is no real `terraform` binary or AWS account available in this
environment, so this configuration was not run through `terraform
init`/`plan`/`apply`. It was checked by hand for HCL syntax consistency
(matching `provider`/`resource`/`data`/`variable`/`output` block shapes
against the patterns this session's lesson and Core exercise both use) and
by cross-referencing every resource and argument name
(`aws_vpc`, `aws_subnet`, `aws_security_group`, `aws_instance`,
`aws_s3_bucket`, `aws_s3_bucket_versioning`, `aws_availability_zones`)
against the AWS provider's documented schema. If you have a real Terraform
CLI and AWS credentials available, running `terraform init && terraform
plan` against this configuration (after supplying real values for `ami`,
`admin_ssh_cidr`, and `bucket_name`) is the best way to confirm it applies
cleanly.
