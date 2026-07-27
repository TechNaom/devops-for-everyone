# Project template: A GPU Training Environment -- main.tf
#
# Fill in the five TODOs below so this configuration provisions a dedicated
# VPC + subnet + security group, one GPU compute instance, and one S3 bucket
# for datasets/checkpoints -- looking up the Availability Zone rather than
# hardcoding it. Read scenario.md before filling these in. Compare against
# solution/ once you've made a genuine attempt.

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

# TODO 1: this configuration needs to know which Availability Zones exist
# in var.region so it can place the subnet in a real one, without
# hardcoding an AZ name that might not exist in every region. Should this
# be a `resource` or a `data` block? Declare it as whichever is correct,
# named `available`, filtering for state = "available".


resource "aws_vpc" "training" {
  cidr_block = var.vpc_cidr

  tags = {
    Name        = "gpu-training-vpc"
    Environment = var.environment
  }
}

resource "aws_subnet" "training" {
  vpc_id            = aws_vpc.training.id
  cidr_block        = var.subnet_cidr
  # TODO 2: reference the first Availability Zone from the data/resource
  # block you declared in TODO 1 (its `names` attribute is a list) --
  # don't hardcode a literal AZ name here.
  availability_zone = "TODO"

  tags = {
    Name        = "gpu-training-subnet"
    Environment = var.environment
  }
}

resource "aws_security_group" "training" {
  name        = "gpu-training-sg"
  description = "Allow admin SSH inbound; all outbound"
  vpc_id      = aws_vpc.training.id

  ingress {
    description = "SSH from admin CIDR"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    # TODO 3: this should come from a variable, not a hardcoded CIDR --
    # which variable declared in variables.tf is this?
    cidr_blocks = ["TODO"]
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "gpu-training-sg"
    Environment = var.environment
  }
}

resource "aws_instance" "gpu_trainer" {
  # TODO 4: which variable supplies the AMI here? (This is the same
  # variable you declared in variables.tf's TODO 1 -- deliberately with no
  # default, per the reasoning from this session's lesson.)
  ami                    = "TODO"
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.training.id
  vpc_security_group_ids = [aws_security_group.training.id]

  tags = {
    Name        = "gpu-training-node"
    Environment = var.environment
  }
}

resource "aws_s3_bucket" "training_artifacts" {
  bucket = var.bucket_name

  tags = {
    Name        = "gpu-training-artifacts"
    Environment = var.environment
  }
}

resource "aws_s3_bucket_versioning" "training_artifacts" {
  bucket = aws_s3_bucket.training_artifacts.id

  versioning_configuration {
    # TODO 5: what status value actually turns versioning ON for this
    # bucket? (Terraform's AWS provider expects "Enabled" or "Suspended"
    # here, not a boolean.)
    status = "TODO"
  }
}
