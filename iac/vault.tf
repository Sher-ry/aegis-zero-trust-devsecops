# HashiCorp Vault Zero-Trust Secrets Management:
# - KV v2 dynamic application credentials
# - Transit AES-256-GCM engine with automatic key rotation
# - PKI secrets engine for short-lived TLS 1.3 mTLS certificates
# - Kubernetes Auth backend with least-privilege ACL policy

resource "vault_mount" "kv_v2" {
  path        = "secret"
  type        = "kv"
  options     = { version = "2" }
  description = "Aegis KV v2 encrypted application secrets"
}

resource "vault_mount" "transit" {
  path        = "transit"
  type        = "transit"
  description = "Aegis Transit encryption-as-a-service (AES-256-GCM)"
}

resource "vault_transit_secret_backend_key" "aegis_dek" {
  backend                = vault_mount.transit.path
  name                   = "aegis-dek"
  type                   = "aes256-gcm96"
  deletion_allowed       = false
  exportable             = false
  auto_rotate_period     = var.key_rotation_period_seconds
  min_decryption_version = 1
}

resource "vault_mount" "pki" {
  path                      = "pki_int"
  type                      = "pki"
  default_lease_ttl_seconds = 86400
  max_lease_ttl_seconds     = 604800
  description               = "Internal PKI issuing short-lived TLS 1.3 certificates"
}

resource "vault_pki_secret_backend_role" "aegis_mtls" {
  backend          = vault_mount.pki.path
  name             = "aegis-mtls-role"
  allowed_domains  = ["aegis-prod.svc.cluster.local", "localhost"]
  allow_subdomains = true
  max_ttl          = 86400
  key_type         = "ec"
  key_bits         = 384
  require_cn       = true
}

resource "vault_kv_secret_v2" "runtime_credentials" {
  mount = vault_mount.kv_v2.path
  name  = "aegis/runtime"
  data_json = jsonencode({
    redis_acl_user  = "aegis_svc"
    redis_acl_pass  = coalesce(var.redis_acl_password, random_password.redis_acl_password.result)
    kafka_sasl_user = "aegis_producer"
    kafka_sasl_pass = coalesce(var.kafka_scram_password, random_password.kafka_scram_password.result)
    tls_min_version = "TLSv1.3"
  })
}

resource "vault_policy" "aegis_api_policy" {
  name   = "aegis-api-least-privilege"
  policy = <<-EOT
    path "secret/data/aegis/runtime" {
      capabilities = ["read"]
    }
    path "transit/datakey/plaintext/aegis-dek" {
      capabilities = ["update"]
    }
    path "transit/keys/aegis-dek/rotate" {
      capabilities = ["update"]
    }
    path "transit/keys/aegis-dek" {
      capabilities = ["read"]
    }
    path "pki_int/issue/aegis-mtls-role" {
      capabilities = ["create", "update"]
    }
  EOT
}

resource "vault_auth_backend" "kubernetes" {
  type = "kubernetes"
}

resource "vault_kubernetes_auth_backend_role" "aegis_api" {
  backend                          = vault_auth_backend.kubernetes.path
  role_name                        = "aegis-api"
  bound_service_account_names      = ["aegis-api-sa"]
  bound_service_account_namespaces = [var.namespace]
  token_ttl                        = 900
  token_max_ttl                    = 3600
  token_policies                   = [vault_policy.aegis_api_policy.name]
}
