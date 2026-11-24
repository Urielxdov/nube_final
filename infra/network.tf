locals {
  az_slots    = var.enable_platform ? { for i, az in var.azs : tostring(i + 1) => az } : {}
  origin_port = local.prod ? 443 : 80
}

resource "aws_vpc" "main" {
  count                = var.enable_platform ? 1 : 0
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = "tecno-vpc" }
}

resource "aws_internet_gateway" "main" {
  count  = var.enable_platform ? 1 : 0
  vpc_id = aws_vpc.main[0].id
}

resource "aws_subnet" "public" {
  for_each          = local.az_slots
  vpc_id            = aws_vpc.main[0].id
  availability_zone = each.value
  cidr_block        = "10.0.${each.key}.0/24"
  tags              = { Name = "tecno-publica-${each.key}" }
}

resource "aws_subnet" "app" {
  for_each          = local.az_slots
  vpc_id            = aws_vpc.main[0].id
  availability_zone = each.value
  cidr_block        = "10.0.${10 + tonumber(each.key)}.0/24"
  tags              = { Name = "tecno-app-${each.key}" }
}

resource "aws_subnet" "data" {
  for_each          = local.az_slots
  vpc_id            = aws_vpc.main[0].id
  availability_zone = each.value
  cidr_block        = "10.0.${20 + tonumber(each.key)}.0/24"
  tags              = { Name = "tecno-datos-${each.key}" }
}

resource "aws_route_table" "public" {
  count  = var.enable_platform ? 1 : 0
  vpc_id = aws_vpc.main[0].id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main[0].id
  }
}

resource "aws_route_table_association" "public" {
  for_each       = aws_subnet.public
  subnet_id      = each.value.id
  route_table_id = aws_route_table.public[0].id
}

resource "aws_eip" "nat" {
  count  = var.enable_platform ? 1 : 0
  domain = "vpc"
}

resource "aws_nat_gateway" "app" {
  count         = var.enable_platform ? 1 : 0
  subnet_id     = aws_subnet.public["1"].id
  allocation_id = aws_eip.nat[0].id
  depends_on    = [aws_internet_gateway.main]
}

resource "aws_route_table" "app" {
  count  = var.enable_platform ? 1 : 0
  vpc_id = aws_vpc.main[0].id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.app[0].id
  }
}

resource "aws_route_table_association" "app" {
  for_each       = aws_subnet.app
  subnet_id      = each.value.id
  route_table_id = aws_route_table.app[0].id
}

resource "aws_route_table" "data" {
  count  = var.enable_platform ? 1 : 0
  vpc_id = aws_vpc.main[0].id
}

resource "aws_route_table_association" "data" {
  for_each       = aws_subnet.data
  subnet_id      = each.value.id
  route_table_id = aws_route_table.data[0].id
}

resource "aws_vpc_endpoint" "s3" {
  count             = var.enable_platform ? 1 : 0
  vpc_id            = aws_vpc.main[0].id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.app[0].id]
}

data "aws_ec2_managed_prefix_list" "cloudfront" {
  count = var.enable_platform ? 1 : 0
  name  = "com.amazonaws.global.cloudfront.origin-facing"
}

resource "aws_security_group" "main" {
  for_each    = var.enable_platform ? toset(["alb", "app", "db"]) : toset([])
  name        = "tecno-${each.key}"
  description = "TecnoSoluciones ${each.key}"
  tags        = { Name = "sg-${each.key}" }
  vpc_id      = aws_vpc.main[0].id
}

resource "aws_vpc_security_group_ingress_rule" "cloudfront" {
  count             = var.enable_platform ? 1 : 0
  security_group_id = aws_security_group.main["alb"].id
  prefix_list_id    = data.aws_ec2_managed_prefix_list.cloudfront[0].id
  from_port         = local.origin_port
  to_port           = local.origin_port
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "api" {
  count                        = var.enable_platform ? 1 : 0
  security_group_id            = aws_security_group.main["app"].id
  referenced_security_group_id = aws_security_group.main["alb"].id
  from_port                    = 8000
  to_port                      = 8000
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "database" {
  count                        = var.enable_platform ? 1 : 0
  security_group_id            = aws_security_group.main["db"].id
  referenced_security_group_id = aws_security_group.main["app"].id
  from_port                    = 5432
  to_port                      = 5432
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "alb" {
  count                        = var.enable_platform ? 1 : 0
  security_group_id            = aws_security_group.main["alb"].id
  referenced_security_group_id = aws_security_group.main["app"].id
  from_port                    = 8000
  to_port                      = 8000
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "app_db" {
  count                        = var.enable_platform ? 1 : 0
  security_group_id            = aws_security_group.main["app"].id
  referenced_security_group_id = aws_security_group.main["db"].id
  from_port                    = 5432
  to_port                      = 5432
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "app_https" {
  count             = var.enable_platform ? 1 : 0
  security_group_id = aws_security_group.main["app"].id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}
