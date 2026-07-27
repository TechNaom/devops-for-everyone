terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

# BUG: this resource is missing a required argument, and one value is
# hardcoded that should be reading from a variable instead. Compare against
# variables.tf and outputs.tf, then fix it. See exercises/index.html (or
# README.md) for the full task instructions.
resource "aws_instance" "gpu_trainer" {
  instance_type = "g4dn.xlarge"

  tags = {
    Name = "gpu-training-node"
  }
}
