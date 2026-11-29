variable "region" {
  type    = string
  default = "us-east-1"
}

variable "profile" {
  type    = string
  default = "lab"
  validation {
    condition     = contains(["lab", "prod"], var.profile)
    error_message = "Usa lab o prod."
  }
}

variable "suffix" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{2,23}[a-z0-9]$", var.suffix))
    error_message = "Usa un sufijo de 4 a 25 caracteres en minúsculas, números y guiones internos."
  }
}

variable "azs" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b"]
  validation {
    condition     = length(distinct(var.azs)) == 2 && length(var.azs) == 2
    error_message = "Indica dos zonas distintas."
  }
}

variable "enable_platform" {
  type    = bool
  default = false
}

variable "enable_lambda" {
  type    = bool
  default = true
}

variable "enable_monitoring" {
  type    = bool
  default = true
}

variable "enable_autoscaling" {
  type    = bool
  default = false
}

variable "campaign" {
  type    = bool
  default = false
}

variable "enable_extra_cloudfront_metrics" {
  type    = bool
  default = false
}

variable "create_iam" {
  type    = bool
  default = false
}

variable "existing_task_role_arn" {
  type    = string
  default = null
}

variable "existing_execution_role_arn" {
  type    = string
  default = null
}

variable "existing_lambda_role_arn" {
  type    = string
  default = null
}

variable "jwt_secret_arn" {
  type    = string
  default = null
}

variable "origin_header_secret" {
  type      = string
  default   = null
  sensitive = true
  validation {
    condition     = var.origin_header_secret == null || can(regex("^[A-Za-z0-9_-]{32,100}$", var.origin_header_secret))
    error_message = "Inyecta 32 a 100 caracteres aleatorios seguros en TF_VAR_origin_header_secret."
  }
}

variable "origin_hostname" {
  type    = string
  default = null
}

variable "origin_certificate_arn" {
  type    = string
  default = null
}

variable "image_sha" {
  type    = string
  default = null
  validation {
    condition     = var.image_sha == null || can(regex("^[a-f0-9]{40}$", var.image_sha))
    error_message = "Proporciona el SHA Git de 40 caracteres de una imagen ya publicada."
  }
}

variable "lambda_zip" {
  type    = string
  default = "miniaturas.zip"
}

variable "alert_email" {
  type    = string
  default = null
}

variable "budget_usd" {
  type    = number
  default = null
  validation {
    condition     = var.budget_usd == null ? true : var.budget_usd > 0
    error_message = "El presupuesto mensual en USD debe ser mayor a cero."
  }
}

variable "rds_engine_version" {
  type    = string
  default = "16"
}

variable "lab_db_instance_class" {
  type    = string
  default = "db.t3.micro"
  validation {
    condition     = contains(["db.t3.micro", "db.t4g.micro"], var.lab_db_instance_class)
    error_message = "Elige db.t3.micro o db.t4g.micro."
  }
}

variable "application_database_secret_arn" {
  type    = string
  default = null
}

variable "backup_retention_days" {
  type        = number
  default     = null
  description = "Sobrescribe la retención de respaldos automáticos de RDS. Nulo conserva 7 días en lab y 35 en prod. Las cuentas con plan gratuito de AWS permiten como máximo 1."
  validation {
    condition     = var.backup_retention_days == null ? true : var.backup_retention_days >= 1 && var.backup_retention_days <= 35
    error_message = "La retención debe estar entre 1 y 35 días."
  }
}
