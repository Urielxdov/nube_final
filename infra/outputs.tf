output "ecr_repository_url" {
  value = aws_ecr_repository.api.repository_url
}

output "application_url" {
  value = var.enable_platform ? "https://${aws_cloudfront_distribution.web[0].domain_name}" : null
}

output "cloudfront_distribution_id" {
  value = try(aws_cloudfront_distribution.web[0].id, null)
}

output "web_bucket" {
  value = try(aws_s3_bucket.main["web"].bucket, null)
}

output "images_bucket" {
  value = try(aws_s3_bucket.main["images"].bucket, null)
}

output "backup_bucket" {
  value = try(aws_s3_bucket.main["backups"].bucket, null)
}

output "private_app_subnets" {
  value = [for subnet in aws_subnet.app : subnet.id]
}

output "app_security_group" {
  value = try(aws_security_group.main["app"].id, null)
}

output "ecs_cluster" {
  value = try(aws_ecs_cluster.main[0].name, null)
}

output "ecs_service" {
  value = try(aws_ecs_service.api[0].name, null)
}

output "database_endpoint" {
  value = try(aws_db_instance.main[0].address, null)
}

output "migration_database_secret_arn" {
  value = try(aws_db_instance.main[0].master_user_secret[0].secret_arn, null)
}

output "alb_dns_name" {
  value = try(aws_lb.main[0].dns_name, null)
}
