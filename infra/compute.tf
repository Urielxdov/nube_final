resource "aws_lb" "main" {
  count                      = var.enable_platform ? 1 : 0
  name                       = "tecno-alb"
  internal                   = false
  load_balancer_type         = "application"
  subnets                    = [for subnet in aws_subnet.public : subnet.id]
  security_groups            = [aws_security_group.main["alb"].id]
  enable_deletion_protection = local.prod
  drop_invalid_header_fields = true
}

resource "aws_lb_target_group" "api" {
  count                = var.enable_platform ? 1 : 0
  name                 = "tecno-api-tg"
  port                 = 8000
  protocol             = "HTTP"
  target_type          = "ip"
  vpc_id               = aws_vpc.main[0].id
  deregistration_delay = 25
  health_check {
    path                = "/api/health"
    matcher             = "200"
    interval            = 15
    timeout             = 6
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

resource "aws_lb_listener" "origin" {
  count             = var.enable_platform ? 1 : 0
  load_balancer_arn = aws_lb.main[0].arn
  port              = local.origin_port
  protocol          = local.prod ? "HTTPS" : "HTTP"
  ssl_policy        = local.prod ? "ELBSecurityPolicy-TLS13-1-2-2021-06" : null
  certificate_arn   = local.prod ? var.origin_certificate_arn : null
  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "application/json"
      message_body = "{\"detail\":\"No autorizado.\"}"
      status_code  = "403"
    }
  }
}

resource "aws_lb_listener_rule" "cloudfront" {
  count        = var.enable_platform ? 1 : 0
  listener_arn = aws_lb_listener.origin[0].arn
  priority     = 10
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api[0].arn
  }
  condition {
    http_header {
      http_header_name = "X-Tecno-Origin"
      values           = [var.origin_header_secret]
    }
  }
  condition {
    path_pattern {
      values = ["/api/*"]
    }
  }
}

resource "aws_ecs_cluster" "main" {
  count = var.enable_platform ? 1 : 0
  name  = "tecno-cluster"
}

resource "aws_cloudwatch_log_group" "api" {
  count             = var.enable_platform ? 1 : 0
  name              = "/ecs/tecno-api"
  retention_in_days = local.prod ? 365 : 14
}

locals {
  container_env = var.enable_platform ? [
    { name = "APP_ENV", value = var.profile },
    { name = "DB_HOST", value = aws_db_instance.main[0].address },
    { name = "DB_NAME", value = aws_db_instance.main[0].db_name },
    { name = "WEB_ORIGIN", value = "https://${aws_cloudfront_distribution.web[0].domain_name}" },
    { name = "S3_BUCKET", value = aws_s3_bucket.main["images"].bucket },
    { name = "S3_REGION", value = var.region }
  ] : []
}

resource "aws_ecs_task_definition" "api" {
  count                    = local.service_enabled ? 1 : 0
  family                   = "tecno-api"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = local.execution_role
  task_role_arn            = local.task_role
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([{
    name                   = "api"
    image                  = "${aws_ecr_repository.api.repository_url}:${var.image_sha}"
    essential              = true
    readonlyRootFilesystem = true
    portMappings           = [{ containerPort = 8000, protocol = "tcp" }]
    environment            = local.container_env
    secrets = [
      { name = "JWT_SECRET", valueFrom = var.jwt_secret_arn },
      { name = "DB_CREDENTIALS", valueFrom = coalesce(var.application_database_secret_arn, aws_db_instance.main[0].master_user_secret[0].secret_arn) }
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.api[0].name
        "awslogs-region"        = var.region
        "awslogs-stream-prefix" = "api"
      }
    }
  }])
}

resource "aws_ecs_service" "api" {
  count                              = local.service_enabled ? 1 : 0
  name                               = "tecno-api"
  cluster                            = aws_ecs_cluster.main[0].id
  task_definition                    = aws_ecs_task_definition.api[0].arn
  desired_count                      = local.capacity_min
  launch_type                        = "FARGATE"
  platform_version                   = "1.4.0"
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  health_check_grace_period_seconds  = 45
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = [for subnet in aws_subnet.app : subnet.id]
    security_groups  = [aws_security_group.main["app"].id]
    assign_public_ip = false
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.api[0].arn
    container_name   = "api"
    container_port   = 8000
  }
  # Cambiados por el pipeline y Application Auto Scaling.
  lifecycle {
    ignore_changes = [task_definition, desired_count]
  }
  depends_on = [aws_lb_listener_rule.cloudfront]
}

resource "aws_appautoscaling_target" "api" {
  count              = local.service_enabled && var.enable_autoscaling ? 1 : 0
  max_capacity       = local.capacity_max
  min_capacity       = local.capacity_min
  resource_id        = "service/${aws_ecs_cluster.main[0].name}/${aws_ecs_service.api[0].name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "api" {
  count              = length(aws_appautoscaling_target.api)
  name               = "tecno-api-cpu"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.api[0].resource_id
  scalable_dimension = aws_appautoscaling_target.api[0].scalable_dimension
  service_namespace  = aws_appautoscaling_target.api[0].service_namespace
  target_tracking_scaling_policy_configuration {
    target_value       = 60
    scale_in_cooldown  = 120
    scale_out_cooldown = 60
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
  }
}
