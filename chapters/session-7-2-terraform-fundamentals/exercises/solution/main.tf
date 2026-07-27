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

# FIXED: the "ami" argument is now supplied via var.ami (declared in
# variables.tf, deliberately with no default -- see that file's comment).
# instance_type now reads from var.instance_type instead of the hardcoded
# literal the buggy version had.
resource "aws_instance" "gpu_trainer" {
  ami           = var.ami
  instance_type = var.instance_type

  tags = {
    Name = "gpu-training-node"
  }
}
