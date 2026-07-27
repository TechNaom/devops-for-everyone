variable "region" {
  description = "AWS region to deploy the training environment into"
  type        = string
  default     = "us-east-1"
}

variable "vpc_cidr" {
  description = "CIDR block for the dedicated training VPC"
  type        = string
  default     = "10.20.0.0/16"
}

variable "subnet_cidr" {
  description = "CIDR block for the training subnet, carved out of vpc_cidr"
  type        = string
  default     = "10.20.1.0/24"
}

variable "instance_type" {
  description = "EC2 instance type for the GPU training node"
  type        = string
  default     = "g4dn.xlarge"
}

# Deliberately no default: an AMI ID is genuinely region- and
# environment-specific -- an ID valid in one region is frequently invalid,
# or points at a different image entirely, in another. Forcing an explicit
# value here catches a stale-or-wrong AMI mistake at `plan` time instead of
# silently deploying a technically-valid-but-wrong default.
variable "ami" {
  description = "AMI ID for the GPU training node (no default -- must be supplied explicitly per region/environment)"
  type        = string
}

# Deliberately no default: a wide-open or wrong default here (e.g.
# "0.0.0.0/0") would silently open SSH to the entire internet the first
# time someone forgot to override it. Forcing an explicit value means
# whoever applies this has to consciously decide who gets SSH access.
variable "admin_ssh_cidr" {
  description = "CIDR block allowed to SSH into the training instance (no default -- must be supplied explicitly, never default to 0.0.0.0/0)"
  type        = string
}

# Deliberately no default: S3 bucket names are globally unique across all
# of AWS, not just this account, so no default could ever be safely reused.
variable "bucket_name" {
  description = "Globally-unique name for the S3 bucket storing training datasets and checkpoints (no default -- must be unique)"
  type        = string
}

variable "environment" {
  description = "Environment tag applied to every resource in this configuration (e.g. dev, staging, prod)"
  type        = string
  default     = "dev"
}
