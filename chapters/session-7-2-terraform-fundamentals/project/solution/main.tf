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

# A data source, not a resource: this configuration never creates,
# modifies, or destroys an Availability Zone -- AZs are a fact about the
# region that AWS defines, not something Terraform could own the lifecycle
# of even if it wanted to. Reading it here means the subnet below never
# hardcodes an AZ name that might not exist if this configuration is ever
# applied against a different region.
data "aws_availability_zones" "available" {
  state = "available"
}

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
  availability_zone = data.aws_availability_zones.available.names[0]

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
    cidr_blocks = [var.admin_ssh_cidr]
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
  ami                    = var.ami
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
    status = "Enabled"
  }
}
