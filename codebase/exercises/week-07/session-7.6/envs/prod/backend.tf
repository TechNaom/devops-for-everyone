# envs/prod/backend.tf
#
# CONSTRAINT: same documented-example status as envs/dev/backend.tf --
# no real S3 bucket or DynamoDB table is reachable here. See that file's
# header comment and README.md for the full explanation.
#
# The only thing that differs from envs/dev/backend.tf is the state
# `key` -- prod's state lives at its own path, in the same bucket, locked
# by the same DynamoDB table but never the same *key*, so a lock held by
# a dev apply can never block (or be confused with) a prod apply.

terraform {
  backend "s3" {
    bucket         = "our-org-tfstate"
    key            = "gpu-training-pool/prod/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "our-org-tfstate-locks"
    encrypt        = true
  }
}
