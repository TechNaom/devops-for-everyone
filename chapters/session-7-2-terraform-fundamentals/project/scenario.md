# Project Scenario: A GPU Training Environment

## The situation

Your ML platform team needs a small, self-contained Terraform configuration
that stands up everything a GPU training job needs from scratch: its own
network, its own compute, and its own storage for datasets and checkpoints.
This is architecturally identical in spirit to the single-instance example
from this session's lesson and Core exercise, but this project asks you to
design the whole multi-resource picture yourself, including the parts a
single `aws_instance` block never had to cover: networking, storage, and
*which* pieces of this configuration should actually be resources Terraform
owns versus data this configuration merely reads.

## Hard requirements

- **A dedicated VPC and subnet** for the training environment — this
  configuration owns this network from scratch, not a shared one another
  team manages.
- **A security group** attached to the training instance, allowing inbound
  SSH only from a configurable admin CIDR block, and all outbound traffic
  (the training job needs to reach the internet to pull datasets and
  report metrics).
- **One GPU-enabled compute instance** (`g4dn.xlarge` or larger), launched
  into that subnet, with that security group attached, and an AMI supplied
  explicitly rather than defaulted.
- **One S3 bucket** for training datasets and checkpoints, with versioning
  enabled (a checkpoint accidentally overwritten shouldn't be
  unrecoverable).
- **The AWS Availability Zone the subnet lands in must be looked up, not
  hardcoded** — hardcoding an AZ name ties the configuration to one
  specific region's AZ naming and breaks the moment it's reused somewhere
  the AZ doesn't exist.

## Questions this project expects you to answer, not just a configuration to write

1. **Which of the five things above should be a `resource`, and which
   (if any) should be a `data` source — and specifically, why is the
   Availability Zone lookup a textbook `data` source rather than a
   `resource`?** (Hint: apply the same ownership question the lesson uses —
   does this configuration get to decide whether the thing lives or dies?)
2. **Which variable in this configuration should deliberately have no
   default, and which are safe to default?** Walk through each variable you
   declare and justify the choice individually, not just for the AMI.
3. **If this configuration's VPC were instead a shared VPC another team
   already manages, what would have to change, and what would go wrong if
   you didn't make that change?** Be specific about what a
   `terraform destroy` run against this configuration would attempt to do
   to that shared VPC if it were still declared as a `resource`.
4. **Two engineers on your team both have this configuration checked out
   locally, with no remote state configured, and both run `terraform apply`
   within a few minutes of each other.** What goes wrong, concretely, and
   why does this project deliberately not ask you to fix it? (This is a
   real limitation of everything covered in this chapter — Session 7.4 is
   entirely about the fix. It's honest to name the problem precisely here
   without solving it yet.)

## How to use these files

Read this scenario in full (you just did). Then open
[`main.tf`](main.tf), [`variables.tf`](variables.tf), and
[`outputs.tf`](outputs.tf) and fill in the `TODO` comments — a VPC, subnet,
security group, GPU instance, S3 bucket, and an availability-zone data
source. Compare against [`solution/README.md`](solution/README.md) once
you've made a genuine attempt — it includes the full reasoning for all four
numbered questions above, not just the finished configuration.
