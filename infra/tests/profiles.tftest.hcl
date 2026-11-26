mock_provider "aws" {
  mock_data "aws_partition" {
    defaults = { partition = "aws" }
  }
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
  mock_resource "aws_db_instance" {
    defaults = {
      address            = "postgres.example.com"
      master_user_secret = [{ secret_arn = "arn:aws:secretsmanager:us-east-1:123456789012:secret:db-abc" }]
    }
  }
}

mock_provider "aws" {
  alias = "global"
}

variables {
  suffix = "ejercicio-local"
}

run "bootstrap_sin_plataforma" {
  command = plan
  assert {
    condition     = length(aws_db_instance.main) == 0 && length(aws_ecs_service.api) == 0
    error_message = "El bootstrap solo debe preparar ECR."
  }
}

run "laboratorio_privado" {
  command = plan
  variables {
    enable_platform        = true
    enable_lambda          = false
    existing_task_role_arn = "arn:aws:iam::123456789012:role/LabRole"
    jwt_secret_arn         = "arn:aws:secretsmanager:us-east-1:123456789012:secret:jwt-abc"
    origin_header_secret   = "simulado-para-probar-el-modulo-terraform"
  }
  assert {
    condition = (
      !aws_db_instance.main[0].publicly_accessible && aws_db_instance.main[0].storage_encrypted &&
      aws_db_instance.main[0].backup_retention_period == 7 && length(aws_subnet.app) == 2 &&
      length(aws_s3_bucket_public_access_block.main) == 3 &&
      !aws_db_instance.main[0].multi_az && aws_lb_listener.origin[0].protocol == "HTTP"
    )
    error_message = "El laboratorio debe aislar RDS y S3 y usar la topología documentada."
  }
}

run "produccion_aislada" {
  command = plan
  variables {
    profile                         = "prod"
    region                          = "mx-central-1"
    azs                             = ["mx-central-1a", "mx-central-1b"]
    enable_platform                 = true
    enable_lambda                   = true
    enable_autoscaling              = true
    create_iam                      = true
    origin_hostname                 = "origen.example.com"
    origin_certificate_arn          = "arn:aws:acm:mx-central-1:123456789012:certificate/01234567-89ab-cdef-0123-456789abcdef"
    jwt_secret_arn                  = "arn:aws:secretsmanager:mx-central-1:123456789012:secret:jwt-abc"
    application_database_secret_arn = "arn:aws:secretsmanager:mx-central-1:123456789012:secret:app-abc"
    origin_header_secret            = "simulado-para-probar-el-modulo-terraform"
    image_sha                       = "0123456789abcdef0123456789abcdef01234567"
  }
  assert {
    condition = (
      aws_db_instance.main[0].multi_az && aws_db_instance.main[0].deletion_protection &&
      aws_db_instance.main[0].backup_retention_period == 35 && aws_lb_listener.origin[0].protocol == "HTTPS" &&
      aws_ecs_service.api[0].desired_count == 2 && aws_appautoscaling_target.api[0].max_capacity == 6 &&
      aws_lambda_function.miniaturas[0].runtime == "python3.12"
    )
    error_message = "El diseño de producción requiere RDS Multi-AZ, HTTPS, escalamiento acotado y Lambda 3.12."
  }
}
