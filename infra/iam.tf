locals {
  iam_platform = var.enable_platform && var.create_iam
  ecs_trust = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow", Principal = { Service = "ecs-tasks.amazonaws.com" }, Action = "sts:AssumeRole"
      Condition = {
        StringEquals = { "aws:SourceAccount" = local.account }
        ArnLike      = { "aws:SourceArn" = "arn:${local.partition}:ecs:${var.region}:${local.account}:*" }
      }
    }]
  })
}

resource "aws_iam_role" "task" {
  count              = local.iam_platform ? 1 : 0
  name               = "tecno-api-tarea"
  assume_role_policy = local.ecs_trust
}

resource "aws_iam_role_policy" "task" {
  count = local.iam_platform ? 1 : 0
  name  = "auth-objetos-tecno"
  role  = aws_iam_role.task[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow", Action = ["s3:PutObject", "s3:GetObject", "s3:GetObjectVersion"]
        Resource = "${aws_s3_bucket.main["images"].arn}/productos/originales/*"
      },
      {
        Effect    = "Allow", Action = "s3:ListBucket"
        Resource  = aws_s3_bucket.main["images"].arn
        Condition = { StringLike = { "s3:prefix" = "productos/originales/*" } }
      }
    ]
  })
}

resource "aws_iam_role" "execution" {
  count              = local.iam_platform ? 1 : 0
  name               = "tecno-api-ejecucion"
  assume_role_policy = local.ecs_trust
}

resource "aws_iam_role_policy" "execution" {
  count = local.iam_platform ? 1 : 0
  name  = "arranque-y-logs"
  role  = aws_iam_role.execution[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
      {
        Effect   = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"]
        Resource = aws_ecr_repository.api.arn
      },
      {
        Effect   = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.api[0].arn}:log-stream:api/*"
      },
      {
        Effect = "Allow", Action = "secretsmanager:GetSecretValue"
        Resource = distinct(compact([
          var.jwt_secret_arn, var.application_database_secret_arn,
          aws_db_instance.main[0].master_user_secret[0].secret_arn
        ]))
      }
    ]
  })
}

resource "aws_iam_role" "lambda" {
  count = local.lambda_enabled && var.create_iam ? 1 : 0
  name  = "tecno-miniaturas-ejecucion"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "lambda" {
  count = length(aws_iam_role.lambda)
  name  = "procesamiento-s3"
  role  = aws_iam_role.lambda[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow", Action = "s3:GetObjectVersion"
        Resource = "${aws_s3_bucket.main["images"].arn}/productos/originales/*"
      },
      {
        Effect   = "Allow", Action = "s3:PutObject"
        Resource = "${aws_s3_bucket.main["images"].arn}/productos/miniaturas/*"
      },
      {
        Effect   = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.lambda[0].arn}:log-stream:*"
      }
    ]
  })
}
