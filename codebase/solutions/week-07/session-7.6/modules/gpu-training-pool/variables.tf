# modules/gpu-training-pool/variables.tf
#
# The declared interface for the gpu-training-pool module: every value a
# call site is required or allowed to pass in. Nothing in this file
# provisions anything by itself (that's main.tf) -- this file is the
# contract, in the Session 7.3 sense: values that genuinely differ per
# call site are variables; values that must stay consistent everywhere
# (the mandatory cost-attribution tag *keys*, the naming pattern) are
# hardcoded conventions inside main.tf instead.

variable "team_name" {
  type        = string
  description = "Owning team. Feeds the mandatory 'Team' cost-attribution tag and the pool's name -- every training pool must be traceable to a team, no exceptions, so this has no default."

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]*$", var.team_name))
    error_message = "team_name must be lowercase alphanumeric with hyphens only (e.g. \"research\", \"finetuning-nlp\")."
  }
}

variable "cost_center" {
  type        = string
  description = "Finance's cost-center code for this pool's spend. Feeds the mandatory 'CostCenter' cost-attribution tag. Required -- a GPU pool with no cost center is exactly the kind of untraceable spend Session 7.5's cost-tagging policy exists to prevent."

  validation {
    condition     = can(regex("^CC-[0-9]{4}$", var.cost_center))
    error_message = "cost_center must match the finance-issued format \"CC-\" followed by exactly 4 digits (e.g. \"CC-4471\")."
  }
}

variable "environment" {
  type        = string
  description = "Which environment this pool belongs to. Feeds the mandatory 'Environment' cost-attribution tag and picks the remote-state key convention this pool's caller is expected to follow."

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "gpu_type" {
  type        = string
  description = "GPU SKU for every node in this pool, e.g. \"a100\", \"h100\", \"l4\", or \"t4\". No sane universal default exists -- every team's workload shape is different, so this is a required choice, not a convention."

  validation {
    condition     = contains(["a100", "h100", "l4", "t4"], var.gpu_type)
    error_message = "gpu_type must be one of: a100, h100, l4, t4."
  }
}

variable "instance_count" {
  type        = number
  description = "Number of GPU-attached instances in this pool."

  validation {
    condition     = var.instance_count >= 1 && var.instance_count <= 64
    error_message = "instance_count must be between 1 and 64 (inclusive)."
  }
}

variable "capacity_type" {
  type        = string
  description = "Whether this pool's instances are \"spot\" (cheaper, preemptible -- fine for fault-tolerant training jobs that checkpoint) or \"on-demand\" (pricier, not preempted -- for anything that can't tolerate an interruption mid-job). Defaults to the safer, more expensive choice so a caller has to opt into spot deliberately."
  default     = "on-demand"

  validation {
    condition     = contains(["spot", "on-demand"], var.capacity_type)
    error_message = "capacity_type must be exactly \"spot\" or \"on-demand\" (not \"spot-instance\", \"on_demand\", or any other spelling)."
  }
}

variable "extra_tags" {
  type        = map(string)
  description = "Optional additional tags a caller wants on top of the mandatory cost-attribution tags this module always sets. Cannot be used to override the reserved keys -- see the validation rule below."
  default     = {}

  validation {
    # This is the "enforces required cost-attribution tags via a variable
    # validation rule" contract this session is built around: a caller
    # cannot pass extra_tags that collide with (and therefore could
    # silently overwrite) the mandatory tags every pool must carry.
    condition = alltrue([
      for k in keys(var.extra_tags) : !contains(
        ["Team", "CostCenter", "Environment", "ManagedBy"], k
      )
    ])
    error_message = "extra_tags cannot set Team, CostCenter, Environment, or ManagedBy -- those are mandatory cost-attribution tags this module sets itself, from team_name/cost_center/environment, and cannot be overridden per call site."
  }
}
