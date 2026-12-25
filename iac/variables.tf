variable "environment" {
  description = "Target deployment environment (dev, staging, prod)"
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of dev, staging, prod."
  }
}

variable "namespace" {
  description = "Hardened Kubernetes namespace for Aegis microservices"
  type        = string
  default     = "aegis-prod"
}

variable "vault_address" {
  description = "HashiCorp Vault endpoint (TLS enforced in production)"
  type        = string
  default     = "https://vault.aegis-prod.svc.cluster.local:8200"
}

variable "kubeconfig_path" {
  description = "Path to kubeconfig file"
  type        = string
  default     = "~/.kube/config"
}

variable "key_rotation_period_seconds" {
  description = "Automatic AES-256-GCM Transit key rotation interval (seconds)"
  type        = number
  default     = 2592000
}

variable "redis_acl_password" {
  description = "Existing Redis ACL password when adopting a local data plane"
  type        = string
  default     = null
  sensitive   = true
}

variable "kafka_scram_password" {
  description = "Existing Kafka producer password when adopting a local data plane"
  type        = string
  default     = null
  sensitive   = true
}
