# Zero-Trust Data Plane configuration (Redis TLS 1.3 + Kafka SASL_SSL ACLs)

resource "kubernetes_config_map_v1" "data_plane_security" {
  metadata {
    name      = "aegis-data-plane-security"
    namespace = kubernetes_namespace_v1.aegis.metadata[0].name
    labels    = local.common_labels
  }
  data = {
    "redis_tls_min_version" = "TLSv1.3"
    "redis_auth_mode"       = "ACL_REQUIRED"
    "kafka_security_proto"  = "SASL_SSL"
    "kafka_sasl_mechanism"  = "SCRAM-SHA-512"
    "kafka_auto_create"     = "false"
    "kafka_topics"          = "aegis.auth.events,aegis.ledger.events,aegis.binary.telemetry,aegis.siem.alerts"
    "siem_export_format"    = "IBM_QRADAR_LEEF_2.0"
  }
}
