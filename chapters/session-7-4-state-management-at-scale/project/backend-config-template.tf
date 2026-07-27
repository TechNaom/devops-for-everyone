# Backend configuration template -- Session 7.4 Pro-path project.
#
# One `terraform { backend "s3" { ... } }` block per state file you decide
# on in state-strategy-template.md. Fill in every TODO. This file is not
# meant to be `terraform init`-ed directly -- each block below belongs in
# its own separate Terraform root module/directory (per Part 3 of the
# chapter: separate directories with their own backend config is the
# safest multi-boundary default), collected here in one file purely so
# the whole strategy is reviewable in one place.

# ---------------------------------------------------------------------
# State file 1: core shared networking (Platform team)
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/core-network.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: bucket policy / IAM condition restricting write access to
    # the Platform team's apply role, and read access to the specific
    # set of roles justified in state-strategy-template.md section 3.
  }
}

# ---------------------------------------------------------------------
# State file 2: EKS control plane (Platform team)
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/eks-control-plane.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: access-control notes
  }
}

# ---------------------------------------------------------------------
# State file 3: Research team GPU node pools
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/research-gpu-pools.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: access-control notes -- who on Research can apply here, and
    # does anyone outside Research need read access to this state
    # (e.g. Platform, for capacity-planning visibility)?
  }
}

# ---------------------------------------------------------------------
# State file 4: Inference/Serving team production networking
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/inference-serving.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: this state file sits closest to live customer traffic --
    # note here whether apply access should require an extra approval
    # step beyond what Research's state file requires, and why.
  }
}

# ---------------------------------------------------------------------
# State file 5: MLOps feature-store infrastructure
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/mlops-feature-store.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: access-control notes -- both Research and Inference READ
    # from the feature store; do either of them need read access to
    # this state file, or only to the feature store's connection
    # details via a separate, narrower channel (e.g. SSM Parameter
    # Store / Secrets Manager output, not raw state access)?
  }
}

# ---------------------------------------------------------------------
# State file 6: CI/CD runner infrastructure (Platform team)
# ---------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket         = "TODO-org-terraform-state"
    key            = "TODO/cicd-runners.tfstate"
    region         = "TODO-aws-region"
    dynamodb_table = "TODO-terraform-locks"
    encrypt        = true
    # TODO: access-control notes
  }
}
