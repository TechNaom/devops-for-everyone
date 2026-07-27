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

# TODO: main.tf references an "ami" for aws_instance.gpu_trainer, but no
# "ami" variable is declared anywhere in this file. Add one -- think about
# whether it should have a default value, and why (the lesson's Part 5
# covers exactly this question for this exact variable).
