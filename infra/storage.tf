resource "aws_s3_bucket" "main" {
  for_each      = var.enable_platform ? local.bucket_names : {}
  bucket        = each.value
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "main" {
  for_each                = aws_s3_bucket.main
  bucket                  = each.value.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "main" {
  for_each = aws_s3_bucket.main
  bucket   = each.value.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_versioning" "main" {
  for_each = aws_s3_bucket.main
  bucket   = each.value.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "main" {
  for_each = aws_s3_bucket.main
  bucket   = each.value.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "backups" {
  count  = var.enable_platform ? 1 : 0
  bucket = aws_s3_bucket.main["backups"].id
  rule {
    id     = "retencion-pg-dump"
    status = "Enabled"
    filter {
      prefix = "postgres/"
    }
    transition {
      days          = 30
      storage_class = "GLACIER"
    }
    expiration {
      days = 180
    }
    noncurrent_version_expiration {
      noncurrent_days = 30
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
  depends_on = [aws_s3_bucket_versioning.main]
}

resource "aws_s3_bucket_cors_configuration" "images" {
  count  = var.enable_platform ? 1 : 0
  bucket = aws_s3_bucket.main["images"].id
  cors_rule {
    allowed_headers = ["Content-Type"]
    allowed_methods = ["POST"]
    allowed_origins = ["https://${aws_cloudfront_distribution.web[0].domain_name}"]
    expose_headers  = ["ETag", "x-amz-version-id"]
    max_age_seconds = 300
  }
}

resource "aws_s3_bucket_policy" "main" {
  for_each = aws_s3_bucket.main
  bucket   = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([{
      Sid       = "RequireTLS"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [each.value.arn, "${each.value.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
      }], each.key == "backups" ? [] : [{
      Sid       = "ReadFromCloudFront"
      Effect    = "Allow"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Action    = "s3:GetObject"
      Resource  = each.key == "images" ? "${each.value.arn}/productos/miniaturas/*" : "${each.value.arn}/*"
      Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.web[0].arn } }
    }])
  })
  depends_on = [aws_s3_bucket_public_access_block.main]
}

resource "aws_cloudwatch_log_group" "lambda" {
  count             = local.lambda_enabled ? 1 : 0
  name              = "/aws/lambda/tecno-miniaturas"
  retention_in_days = local.prod ? 365 : 14
}

resource "aws_lambda_function" "miniaturas" {
  count            = local.lambda_enabled ? 1 : 0
  function_name    = "tecno-miniaturas"
  handler          = "handler.lambda_handler"
  role             = local.lambda_role
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  filename         = var.lambda_zip
  source_code_hash = try(filebase64sha256(var.lambda_zip), null)
  memory_size      = 512
  timeout          = 30
  depends_on       = [aws_cloudwatch_log_group.lambda, aws_iam_role_policy.lambda]
}

resource "aws_lambda_permission" "images" {
  count          = local.lambda_enabled ? 1 : 0
  statement_id   = "AllowTecnoImages"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.miniaturas[0].function_name
  principal      = "s3.amazonaws.com"
  source_arn     = aws_s3_bucket.main["images"].arn
  source_account = local.account
}

resource "aws_s3_bucket_notification" "images" {
  count  = local.lambda_enabled ? 1 : 0
  bucket = aws_s3_bucket.main["images"].id
  lambda_function {
    lambda_function_arn = aws_lambda_function.miniaturas[0].arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "productos/originales/"
  }
  depends_on = [aws_lambda_permission.images, aws_s3_bucket_versioning.main]
}
