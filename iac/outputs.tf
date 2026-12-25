output "namespace_name" {
  description = "Provisioned hardened Kubernetes namespace"
  value       = kubernetes_namespace_v1.aegis.metadata[0].name
}

output "vault_transit_key_name" {
  description = "Vault Transit AES-256-GCM key identifier"
  value       = vault_transit_secret_backend_key.aegis_dek.name
}

output "vault_policy_name" {
  description = "Least-privilege Vault policy bound to Aegis API"
  value       = vault_policy.aegis_api_policy.name
}
