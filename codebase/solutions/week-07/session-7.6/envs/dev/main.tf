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

  # Fixed: "spot" is one of the module's two allowed capacity_type values
  # (the exercise version shipped "spot-instance", which isn't). dev is
  # exactly the case spot capacity is for -- the research team's
  # fast-iteration training jobs here can tolerate a preemption.
  capacity_type = "spot"
}

output "pool_id" {
  value = module.research_dev_pool.node_pool_id
}

output "resolved_tags" {
  value = module.research_dev_pool.resolved_tags
}
