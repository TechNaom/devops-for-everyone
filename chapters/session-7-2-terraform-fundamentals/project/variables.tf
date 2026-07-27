# Project template: A GPU Training Environment -- variables.tf
#
# Fill in the TODOs below. Read scenario.md first -- Question 2 specifically
# asks you to justify, per variable, whether it should have a default.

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

# TODO 1: declare an "ami" variable for the GPU training instance. Should
# this have a default value? Justify your answer in writing (Question 2 in
# scenario.md) before you decide -- the lesson's Part 5 already covers the
# exact reasoning this variable needs.


variable "admin_ssh_cidr" {
  description = "CIDR block allowed to SSH into the training instance"
  type        = string
}

variable "bucket_name" {
  description = "Globally-unique name for the S3 bucket storing training datasets and checkpoints"
  type        = string
}

variable "environment" {
  description = "Environment tag applied to every resource in this configuration (e.g. dev, staging, prod)"
  type        = string
  default     = "dev"
}
