# Project template: A GPU Training Environment -- outputs.tf
#
# Fill in the one TODO below. Everything else other configurations,
# scripts, or humans need after `apply` should be exposed here -- not left
# for someone to go find by hand in the AWS console.

output "vpc_id" {
  description = "ID of the dedicated training VPC"
  value       = aws_vpc.training.id
}

output "subnet_id" {
  description = "ID of the training subnet"
  value       = aws_subnet.training.id
}

output "instance_id" {
  description = "ID of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.id
}

# TODO: add an output named "instance_public_ip" exposing the GPU training
# instance's public IP -- this is the value someone actually needs to SSH
# into the box and kick off a training run.


output "bucket_name" {
  description = "Name of the S3 bucket storing training datasets and checkpoints"
  value       = aws_s3_bucket.training_artifacts.id
}
