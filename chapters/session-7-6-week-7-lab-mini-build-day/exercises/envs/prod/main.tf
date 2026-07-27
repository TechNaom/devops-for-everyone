# envs/prod/main.tf
#
# A root module calling the SAME gpu-training-pool module (Session 7.3's
# reuse story, made literal) for the inference team's prod fine-tuning
# pool. prod runs a long fine-tuning job that cannot tolerate a
# mid-checkpoint preemption, which is why capacity_type here is
# "on-demand", not "spot" -- the opposite trade-off from envs/dev/main.tf,
# made deliberately, not by accident.

terraform {
  required_providers {
    cloud = {
      source  = "our-org/cloud"
      version = "~> 2.0"
    }
  }
}

provider "cloud" {
  region = "us-east-1"
}

module "finetuning_prod_pool" {
  source = "../../modules/gpu-training-pool"

  team_name = "finetuning"
  # BUG: cost_center is a REQUIRED variable (modules/gpu-training-pool/
  # variables.tf has no `default` for it) -- it feeds the mandatory
  # "CostCenter" cost-attribution tag every pool must carry. Omitting it
  # entirely means this call site never supplies it at all. This is the
  # exact failure Session 7.5's cost-tagging policy is built to prevent:
  # a real GPU pool provisioned with no traceable cost center. Find it,
  # and fix it, before moving on.
  environment    = "prod"
  gpu_type       = "h100"
  instance_count = 8
  capacity_type  = "on-demand"
}

output "pool_id" {
  value = module.finetuning_prod_pool.node_pool_id
}

output "resolved_tags" {
  value = module.finetuning_prod_pool.resolved_tags
}
