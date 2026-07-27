# envs/dev/main.tf
#
# A root module calling the gpu-training-pool module (Session 7.3's
# call-site pattern) for the research team's dev training pool. dev is
# where the research team iterates fast and can tolerate interruption,
# which is exactly the case spot capacity is for.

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

module "research_dev_pool" {
  source = "../../modules/gpu-training-pool"

  team_name      = "research"
  cost_center    = "CC-4471"
  environment    = "dev"
  gpu_type       = "a100"
  instance_count = 2

  # BUG: this is not one of the module's allowed capacity_type values
  # ("spot" or "on-demand" -- see modules/gpu-training-pool/variables.tf).
  # A real `terraform plan` would reject this immediately at the
  # variable's validation block; validate_module_usage.py exists
  # specifically to catch exactly this kind of thing without a real
  # terraform binary available. Find it, and fix it, before moving on.
  capacity_type = "spot-instance"
}

output "pool_id" {
  value = module.research_dev_pool.node_pool_id
}

output "resolved_tags" {
  value = module.research_dev_pool.resolved_tags
}
