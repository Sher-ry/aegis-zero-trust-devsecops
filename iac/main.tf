locals {
  common_labels = {
    "app.kubernetes.io/part-of"    = "aegis-platform"
    "app.kubernetes.io/managed-by" = "terraform"
    "aegis.comsats.edu.pk/env"     = var.environment
    "aegis.comsats.edu.pk/course"  = "CYC386"
  }
}

resource "random_password" "redis_acl_password" {
  length  = 32
  special = false
}

resource "random_password" "kafka_scram_password" {
  length  = 32
  special = false
}
