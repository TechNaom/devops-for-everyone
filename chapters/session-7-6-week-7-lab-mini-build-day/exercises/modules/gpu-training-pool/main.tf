# modules/gpu-training-pool/main.tf
#
# The module's internal resources -- the "function body" in Session 7.3's
# function analogy. Callers (envs/dev/main.tf, envs/prod/main.tf) never
# write any of this themselves; they only supply the variables declared
# in variables.tf and read the values declared in outputs.tf.

terraform {
  required_providers {
    cloud = {
      source  = "our-org/cloud"
      version = "~> 2.0"
    }
  }
}

locals {
  # The naming convention every pool follows, regardless of caller --
  # this is a hardcoded convention (Session 7.3, Part 2), not a variable,
  # because a consistent naming pattern across every team's pool is the
  # entire point: nobody should be free to invent their own.
  pool_name = "${var.team_name}-${var.gpu_type}-training-pool"

  # The mandatory cost-attribution tags every pool carries, no matter who
  # calls this module or what capacity_type they choose. These four keys
  # are exactly what Session 7.5's cost-tagging policy requires on every
  # GPU resource; variables.tf's validation on team_name/cost_center/
  # environment is what actually keeps these values non-empty and
  # correctly formatted, and extra_tags' validation rule is what stops a
  # caller from silently overwriting any of them.
  mandatory_tags = {
    Team        = var.team_name
    CostCenter  = var.cost_center
    Environment = var.environment
    ManagedBy   = "terraform"
  }

  resolved_tags = merge(local.mandatory_tags, var.extra_tags)
}

resource "cloud_gpu_node_pool" "this" {
  name           = local.pool_name
  gpu_type       = var.gpu_type
  node_count     = var.instance_count
  capacity_type  = var.capacity_type # "spot" or "on-demand" -- Session 7.5
  tags           = local.resolved_tags
}
