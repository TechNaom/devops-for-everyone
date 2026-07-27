variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 instance type for the GPU training node"
  type        = string
  default     = "g4dn.xlarge"
}

# FIXED: main.tf references var.ami, but the buggy version of this file
# never declared it. Deliberately no default: an AMI ID is genuinely
# region- and environment-specific (an AMI ID valid in one region is
# frequently invalid in another), so forcing an explicit value at apply
# time catches a stale-or-wrong AMI mistake at `plan` instead of silently
# deploying a technically-valid-but-wrong default.
variable "ami" {
  description = "AMI ID for the GPU training node (no default -- must be supplied explicitly per region/environment)"
  type        = string
}
