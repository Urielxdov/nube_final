terraform {
  required_version = ">= 1.10, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.43.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Proyecto = "TecnoSoluciones", Ambiente = var.profile }
  }
}

provider "aws" {
  alias  = "global"
  region = "us-east-1"
}

data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}

locals {
  prod = var.profile == "prod"
  bucket_names = {
    web     = "tecno-web-${var.suffix}"
    images  = "tecno-imagenes-${var.suffix}"
    backups = "tecno-respaldos-${var.suffix}"
  }
  account         = data.aws_caller_identity.current.account_id
  partition       = data.aws_partition.current.partition
  service_enabled = var.enable_platform && var.image_sha != null
  lambda_enabled  = var.enable_platform && var.enable_lambda
  capacity_min    = var.campaign ? 8 : 2
  capacity_max    = var.campaign ? 20 : 6
  task_role       = var.create_iam ? try(aws_iam_role.task[0].arn, null) : var.existing_task_role_arn
  execution_role  = var.create_iam ? try(aws_iam_role.execution[0].arn, null) : coalesce(var.existing_execution_role_arn, var.existing_task_role_arn, "unused")
  lambda_role     = var.create_iam ? try(aws_iam_role.lambda[0].arn, null) : coalesce(var.existing_lambda_role_arn, var.existing_task_role_arn, "unused")
}

resource "terraform_data" "guards" {
  lifecycle {
    precondition {
      condition     = !var.campaign || (local.prod && local.service_enabled && var.enable_autoscaling)
      error_message = "La capacidad de campaña requiere producción, servicio y escalamiento autorizado."
    }
    precondition {
      condition = !var.enable_platform || (
        length(var.azs) == 2 && alltrue([for az in var.azs : startswith(az, var.region)]) &&
        (var.create_iam || var.existing_task_role_arn != null)
      )
      error_message = "Configura dos AZ de la región y un rol existente autorizado o habilita roles nuevos."
    }
    precondition {
      condition = !var.enable_platform || (
        var.jwt_secret_arn != null && var.origin_header_secret != null &&
        (!local.prod || (var.origin_hostname != null && var.origin_certificate_arn != null))
      )
      error_message = "La plataforma necesita el ARN de JWT y el control de origen. Producción requiere hostname y ACM del ALB."
    }
    precondition {
      condition     = !local.prod || !var.enable_platform || (var.create_iam && (!local.service_enabled || var.application_database_secret_arn != null))
      error_message = "El perfil de producción requiere roles separados y un secreto de base de datos de aplicación al habilitar ECS."
    }
    precondition {
      condition     = var.budget_usd == null || var.alert_email != null
      error_message = "El presupuesto requiere un correo de aviso."
    }
  }
}

resource "aws_ecr_repository" "api" {
  name                 = "tecno-api"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "api" {
  repository = aws_ecr_repository.api.name
  policy = jsonencode({ rules = [{
    rulePriority = 1
    description  = "Conservar las 30 últimas imágenes"
    selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 30 }
    action       = { type = "expire" }
  }] })
}
