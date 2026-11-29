resource "aws_db_subnet_group" "main" {
  count      = var.enable_platform ? 1 : 0
  name       = "tecno-datos"
  subnet_ids = [for subnet in aws_subnet.data : subnet.id]
}

resource "aws_db_parameter_group" "main" {
  count  = var.enable_platform ? 1 : 0
  family = "postgres16"
  name   = "tecno-postgres16"
  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }
}

resource "aws_db_instance" "main" {
  count                       = var.enable_platform ? 1 : 0
  identifier                  = "tecno-postgres"
  engine                      = "postgres"
  engine_version              = var.rds_engine_version
  instance_class              = local.prod ? "db.t4g.small" : var.lab_db_instance_class
  allocated_storage           = local.prod ? 50 : 20
  storage_type                = "gp3"
  storage_encrypted           = true
  publicly_accessible         = false
  multi_az                    = local.prod
  db_name                     = "tecno"
  username                    = "tecno_owner"
  manage_master_user_password = true
  parameter_group_name        = aws_db_parameter_group.main[0].name
  db_subnet_group_name        = aws_db_subnet_group.main[0].name
  vpc_security_group_ids      = [aws_security_group.main["db"].id]
  backup_retention_period     = coalesce(var.backup_retention_days, local.prod ? 35 : 7)
  copy_tags_to_snapshot       = true
  deletion_protection         = local.prod
  skip_final_snapshot         = false
  final_snapshot_identifier   = "tecno-final-${var.suffix}"
  delete_automated_backups    = false
}
