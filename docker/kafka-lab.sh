#!/usr/bin/env bash
set -euo pipefail

PATH="/opt/kafka/bin:$PATH"
admin=(--bootstrap-server kafka:9093 --command-config /run/aegis/admin.properties)

case "${1:?specify start, ready, or topics}" in
  start)
    if [[ ! -f /var/lib/kafka/data/meta.properties ]]; then
      kafka-storage.sh format --config /run/aegis/kafka.properties --cluster-id "$KAFKA_CLUSTER_ID" \
        --add-scram "SCRAM-SHA-512=[name=aegis_broker,password=${KAFKA_BROKER_PASSWORD}]" \
        --add-scram "SCRAM-SHA-512=[name=aegis_producer,password=${KAFKA_PRODUCER_PASSWORD}]" \
        --add-scram "SCRAM-SHA-512=[name=aegis_worker,password=${KAFKA_WORKER_PASSWORD}]"
    fi
    exec kafka-server-start.sh /run/aegis/kafka.properties
    ;;
  ready)
    kafka-topics.sh "${admin[@]}" --list > /dev/null
    ;;
  topics)
    for topic in aegis.auth.events aegis.ledger.events aegis.binary.telemetry aegis.siem.alerts; do
      kafka-topics.sh "${admin[@]}" --create --if-not-exists --topic "$topic" --partitions 1 --replication-factor 1
    done
    kafka-acls.sh "${admin[@]}" --add --allow-principal User:aegis_producer --operation Write \
      --topic aegis. --resource-pattern-type prefixed
    kafka-acls.sh "${admin[@]}" --add --allow-principal User:aegis_worker --operation Read \
      --topic aegis. --group aegis-security-workers --resource-pattern-type prefixed
    ;;
  *)
    exit 2
    ;;
esac
