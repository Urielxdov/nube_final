locals {
  monitoring = var.enable_platform && var.enable_monitoring
  ecs_dimensions = local.service_enabled ? {
    ClusterName = aws_ecs_cluster.main[0].name, ServiceName = aws_ecs_service.api[0].name
  } : {}
  alb_dimensions = var.enable_platform ? {
    LoadBalancer = aws_lb.main[0].arn_suffix, TargetGroup = aws_lb_target_group.api[0].arn_suffix
  } : {}
  rds_dimensions    = var.enable_platform ? { DBInstanceIdentifier = aws_db_instance.main[0].identifier } : {}
  cf_dimensions     = var.enable_platform ? { DistributionId = aws_cloudfront_distribution.web[0].id, Region = "Global" } : {}
  lambda_dimensions = local.lambda_enabled ? { FunctionName = aws_lambda_function.miniaturas[0].function_name } : {}
  metrics = {
    ecs_cpu = {
      enabled    = local.service_enabled, namespace = "AWS/ECS", metric = "CPUUtilization",
      dimensions = local.ecs_dimensions, threshold = 75, period = 60, evaluations = 5,
      stat       = "Average", extended = null, comparison = "GreaterThanThreshold"
    }
    ecs_memoria = {
      enabled    = local.service_enabled, namespace = "AWS/ECS", metric = "MemoryUtilization",
      dimensions = local.ecs_dimensions, threshold = 80, period = 60, evaluations = 5,
      stat       = "Average", extended = null, comparison = "GreaterThanThreshold"
    }
    alb_latencia = {
      enabled    = var.enable_platform, namespace = "AWS/ApplicationELB", metric = "TargetResponseTime",
      dimensions = local.alb_dimensions, threshold = 0.8, period = 60, evaluations = 5,
      stat       = null, extended = "p95", comparison = "GreaterThanThreshold"
    }
    alb_destinos_no_sanos = {
      enabled    = var.enable_platform, namespace = "AWS/ApplicationELB", metric = "UnHealthyHostCount",
      dimensions = local.alb_dimensions, threshold = 1, period = 60, evaluations = 2,
      stat       = "Maximum", extended = null, comparison = "GreaterThanOrEqualToThreshold"
    }
    rds_cpu = {
      enabled    = var.enable_platform, namespace = "AWS/RDS", metric = "CPUUtilization",
      dimensions = local.rds_dimensions, threshold = 80, period = 300, evaluations = 1,
      stat       = "Average", extended = null, comparison = "GreaterThanThreshold"
    }
    rds_conexiones = {
      enabled    = var.enable_platform, namespace = "AWS/RDS", metric = "DatabaseConnections",
      dimensions = local.rds_dimensions, threshold = 80, period = 300, evaluations = 1,
      stat       = "Maximum", extended = null, comparison = "GreaterThanThreshold"
    }
    rds_espacio = {
      enabled    = var.enable_platform, namespace = "AWS/RDS", metric = "FreeStorageSpace",
      dimensions = local.rds_dimensions, threshold = 2147483648, period = 300, evaluations = 1,
      stat       = "Minimum", extended = null, comparison = "LessThanThreshold"
    }
    cloudfront_5xx = {
      enabled    = var.enable_platform, namespace = "AWS/CloudFront", metric = "5xxErrorRate",
      dimensions = local.cf_dimensions, threshold = 1, period = 300, evaluations = 1,
      stat       = "Average", extended = null, comparison = "GreaterThanThreshold"
    }
    cloudfront_cache = {
      enabled    = var.enable_platform && var.enable_extra_cloudfront_metrics, namespace = "AWS/CloudFront", metric = "CacheHitRate",
      dimensions = local.cf_dimensions, threshold = 70, period = 300, evaluations = 1,
      stat       = "Average", extended = null, comparison = "LessThanThreshold"
    }
    lambda_errores = {
      enabled    = local.lambda_enabled, namespace = "AWS/Lambda", metric = "Errors",
      dimensions = local.lambda_dimensions, threshold = 1, period = 300, evaluations = 1,
      stat       = "Sum", extended = null, comparison = "GreaterThanOrEqualToThreshold"
    }
    login_fallido = {
      enabled    = var.enable_platform, namespace = "TecnoSoluciones", metric = "LoginFallido",
      dimensions = {}, threshold = 50, period = 300, evaluations = 1,
      stat       = "Sum", extended = null, comparison = "GreaterThanThreshold"
    }
  }
  active_metrics = { for k, m in local.metrics : k => m if local.monitoring && m.enabled }
  alb_ratio      = "IF(req > 0, 100 * FILL(err, 0) / req, 0)"
}

resource "aws_sns_topic" "alerts" {
  count = local.monitoring ? 1 : 0
  name  = "tecno-alertas"
}

resource "aws_sns_topic_subscription" "email" {
  count     = local.monitoring && var.alert_email != null ? 1 : 0
  topic_arn = aws_sns_topic.alerts[0].arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_log_metric_filter" "login" {
  count          = local.monitoring ? 1 : 0
  name           = "tecno-login-fallido"
  log_group_name = aws_cloudwatch_log_group.api[0].name
  pattern        = "\"login_fallido\""
  metric_transformation {
    name          = "LoginFallido"
    namespace     = "TecnoSoluciones"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_metric_alarm" "standard" {
  for_each            = { for k, m in local.active_metrics : k => m if m.namespace != "AWS/CloudFront" }
  alarm_name          = "tecno-${each.key}"
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.dimensions
  comparison_operator = each.value.comparison
  threshold           = each.value.threshold
  evaluation_periods  = each.value.evaluations
  period              = each.value.period
  statistic           = each.value.stat
  extended_statistic  = each.value.extended
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts[0].arn]
}

resource "aws_sns_topic" "global_alerts" {
  provider = aws.global
  count    = local.monitoring && var.region != "us-east-1" ? 1 : 0
  name     = "tecno-alertas-cloudfront"
}

resource "aws_sns_topic_subscription" "global_email" {
  provider  = aws.global
  count     = length(aws_sns_topic.global_alerts) > 0 && var.alert_email != null ? 1 : 0
  topic_arn = aws_sns_topic.global_alerts[0].arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_metric_alarm" "global" {
  provider            = aws.global
  for_each            = { for k, m in local.active_metrics : k => m if m.namespace == "AWS/CloudFront" }
  alarm_name          = "tecno-${each.key}"
  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.dimensions
  comparison_operator = each.value.comparison
  threshold           = each.value.threshold
  evaluation_periods  = each.value.evaluations
  period              = each.value.period
  statistic           = each.value.stat
  treat_missing_data  = "notBreaching"
  alarm_actions       = [var.region == "us-east-1" ? aws_sns_topic.alerts[0].arn : aws_sns_topic.global_alerts[0].arn]
}

resource "aws_cloudwatch_metric_alarm" "alb_errors" {
  count               = local.monitoring ? 1 : 0
  alarm_name          = "tecno-alb-5xx-porcentaje"
  comparison_operator = "GreaterThanThreshold"
  threshold           = 1
  evaluation_periods  = 1
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts[0].arn]
  metric_query {
    id          = "ratio"
    expression  = local.alb_ratio
    label       = "Errores 5xx de destinos (%)"
    return_data = true
  }
  metric_query {
    id = "err"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "HTTPCode_Target_5XX_Count"
      period      = 300
      stat        = "Sum"
      dimensions  = local.alb_dimensions
    }
  }
  metric_query {
    id = "req"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "RequestCount"
      period      = 300
      stat        = "Sum"
      dimensions  = local.alb_dimensions
    }
  }
}

resource "aws_cloudwatch_dashboard" "operations" {
  count          = local.monitoring ? 1 : 0
  dashboard_name = "TecnoSoluciones-Operacion"
  dashboard_body = jsonencode({
    widgets = concat([
      for name, m in local.active_metrics : {
        type = "metric", width = 8, height = 5
        properties = {
          title   = name, region = m.namespace == "AWS/CloudFront" ? "us-east-1" : var.region,
          stat    = coalesce(m.stat, m.extended), period = m.period
          metrics = [concat([m.namespace, m.metric], flatten([for k, v in m.dimensions : [k, v]]))]
        }
      }
      ], [{
        type = "metric", width = 8, height = 5
        properties = {
          title = "Errores ALB (%)", region = var.region, period = 300, stat = "Sum"
          metrics = [
            [{ expression = local.alb_ratio, id = "ratio" }],
            concat(["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count"], flatten([
              for k, v in local.alb_dimensions : [k, v]
            ]), [{ id = "err", visible = false }]),
            concat(["AWS/ApplicationELB", "RequestCount"], flatten([
              for k, v in local.alb_dimensions : [k, v]
            ]), [{ id = "req", visible = false }])
          ]
        }
    }])
  })
}

resource "aws_budgets_budget" "monthly" {
  count        = var.budget_usd != null && var.alert_email != null ? 1 : 0
  name         = "tecno-control-mensual-${var.suffix}"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  cost_filter {
    name   = "TagKeyValue"
    values = ["user:Proyecto$TecnoSoluciones"]
  }
  dynamic "notification" {
    for_each = [80, 100]
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = "ACTUAL"
      subscriber_email_addresses = [var.alert_email]
    }
  }
}
