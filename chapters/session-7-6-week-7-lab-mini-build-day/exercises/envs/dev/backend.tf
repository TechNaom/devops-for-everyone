# envs/dev/backend.tf
#
# CONSTRAINT: there is no real S3 bucket or DynamoDB table reachable in
# this environment -- this file is a documented EXAMPLE of Session 7.4's
# remote-state-with-locking pattern, not something you can actually run
# `terraform init` against. It exists so the shape of a real backend
# config is part of this build, the same way this whole exercise set has
# no real `terraform` binary available at all (see README.md).
#
# Notice the state `key` is scoped to this one environment
# ("gpu-training-pool/dev/...") -- dev and prod each get their OWN state
# file, the "separate state files per environment" strategy Session 7.4
# named as the safest default, specifically so a mistake made here has no
# path to touch prod's state at all.

terraform {
  backend "s3" {
    bucket         = "our-org-tfstate"
    key            = "gpu-training-pool/dev/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "our-org-tfstate-locks" # implements the actual lock (Session 7.4, Part 3)
    encrypt        = true
  }
}
