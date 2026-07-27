output "instance_id" {
  description = "ID of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.id
}

output "instance_public_ip" {
  description = "Public IP of the provisioned GPU training instance"
  value       = aws_instance.gpu_trainer.public_ip
}
