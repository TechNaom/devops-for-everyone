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

output "instance_public_ip" {
  description = "Public IP of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.public_ip
}

output "bucket_name" {
  description = "Name of the S3 bucket storing training datasets and checkpoints"
  value       = aws_s3_bucket.training_artifacts.id
}
