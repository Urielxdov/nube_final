data "aws_cloudfront_cache_policy" "disabled" {
  count = var.enable_platform ? 1 : 0
  name  = "Managed-CachingDisabled"
}

data "aws_cloudfront_cache_policy" "optimized" {
  count = var.enable_platform ? 1 : 0
  name  = "Managed-CachingOptimized"
}

data "aws_cloudfront_origin_request_policy" "api" {
  count = var.enable_platform ? 1 : 0
  name  = "Managed-AllViewerExceptHostHeader"
}

data "aws_cloudfront_response_headers_policy" "web" {
  count = var.enable_platform ? 1 : 0
  name  = "Managed-SecurityHeadersPolicy"
}

resource "aws_cloudfront_origin_access_control" "web" {
  count                             = var.enable_platform ? 1 : 0
  name                              = "tecno-s3-${var.suffix}"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_function" "spa" {
  count   = var.enable_platform ? 1 : 0
  name    = "tecno-spa-${var.suffix}"
  runtime = "cloudfront-js-2.0"
  publish = true
  code    = file("${path.module}/spa.js")
}

resource "aws_cloudfront_function" "images" {
  count   = var.enable_platform ? 1 : 0
  name    = "tecno-imagenes-${var.suffix}"
  runtime = "cloudfront-js-2.0"
  publish = true
  code    = file("${path.module}/images.js")
}

resource "aws_cloudfront_distribution" "web" {
  count               = var.enable_platform ? 1 : 0
  enabled             = true
  is_ipv6_enabled     = true
  default_root_object = "index.html"
  comment             = "TecnoSoluciones ${var.profile}"
  price_class         = "PriceClass_100"

  dynamic "origin" {
    for_each = toset(["web", "images"])
    content {
      domain_name              = aws_s3_bucket.main[origin.value].bucket_regional_domain_name
      origin_id                = origin.value
      origin_access_control_id = aws_cloudfront_origin_access_control.web[0].id
    }
  }

  origin {
    domain_name = local.prod ? var.origin_hostname : aws_lb.main[0].dns_name
    origin_id   = "alb"
    custom_header {
      name  = "X-Tecno-Origin"
      value = var.origin_header_secret
    }
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = local.prod ? "https-only" : "http-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    target_origin_id           = "web"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    viewer_protocol_policy     = "redirect-to-https"
    cache_policy_id            = data.aws_cloudfront_cache_policy.disabled[0].id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.web[0].id
    compress                   = true
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.spa[0].arn
    }
  }

  ordered_cache_behavior {
    path_pattern             = "/api/*"
    target_origin_id         = "alb"
    allowed_methods          = ["DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"]
    cached_methods           = ["GET", "HEAD"]
    viewer_protocol_policy   = "redirect-to-https"
    cache_policy_id          = data.aws_cloudfront_cache_policy.disabled[0].id
    origin_request_policy_id = data.aws_cloudfront_origin_request_policy.api[0].id
    compress                 = true
  }

  ordered_cache_behavior {
    path_pattern               = "/imagenes/*"
    target_origin_id           = "images"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    viewer_protocol_policy     = "redirect-to-https"
    cache_policy_id            = data.aws_cloudfront_cache_policy.optimized[0].id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.web[0].id
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.images[0].arn
    }
  }

  ordered_cache_behavior {
    path_pattern               = "/assets/*"
    target_origin_id           = "web"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    viewer_protocol_policy     = "redirect-to-https"
    cache_policy_id            = data.aws_cloudfront_cache_policy.optimized[0].id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.web[0].id
    compress                   = true
  }

  dynamic "custom_error_response" {
    for_each = [403, 404, 500, 502, 503, 504]
    content {
      error_code            = custom_error_response.value
      error_caching_min_ttl = 0
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

resource "aws_cloudfront_monitoring_subscription" "additional" {
  count           = var.enable_platform && var.enable_extra_cloudfront_metrics ? 1 : 0
  distribution_id = aws_cloudfront_distribution.web[0].id
  monitoring_subscription {
    realtime_metrics_subscription_config {
      realtime_metrics_subscription_status = "Enabled"
    }
  }
}
