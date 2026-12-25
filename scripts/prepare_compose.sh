#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
umask 077
mkdir -p runtime/compose/logs

if [[ ! -s runtime/certs/ca.crt ]]; then
  bash scripts/generate_certs.sh
fi

env_file=runtime/compose/lab.env
if [[ ! -s "$env_file" ]]; then
  cluster_id=$(openssl rand -base64 16 | tr '+/' '-_' | tr -d '=')
  {
    printf 'KAFKA_CLUSTER_ID=%s\n' "$cluster_id"
    for name in VAULT_DEV_ROOT_TOKEN_ID REDIS_PASSWORD KAFKA_BROKER_PASSWORD KAFKA_PRODUCER_PASSWORD \
      KAFKA_WORKER_PASSWORD KAFKA_KEYSTORE_PASSWORD AEGIS_EVENT_SIGNING_KEY GRAFANA_PASSWORD; do
      printf '%s=%s\n' "$name" "$(openssl rand -hex 32)"
    done
  } > "$env_file.tmp"
  mv "$env_file.tmp" "$env_file"
fi
source "$env_file"

setfacl -m u:10001:r-- runtime/certs/server.key
setfacl -m u:999:r-- runtime/certs/redis.key
setfacl -m u:10001:rwx,d:u:10001:rwx runtime/compose/logs
printf 'user default off\nuser aegis_svc on >%s ~aegis:* +ping +get +set +setex +del +exists +expire +incr +incrby +ttl +scan +multi +exec +client|setinfo\n' \
  "$REDIS_PASSWORD" > runtime/compose/redis.acl
setfacl -m u:999:r-- runtime/compose/redis.acl

printf '%s\n' \
  "KAFKA_CLUSTER_ID=$KAFKA_CLUSTER_ID" \
  "KAFKA_BROKER_PASSWORD=$KAFKA_BROKER_PASSWORD" \
  "KAFKA_PRODUCER_PASSWORD=$KAFKA_PRODUCER_PASSWORD" \
  "KAFKA_WORKER_PASSWORD=$KAFKA_WORKER_PASSWORD" > runtime/compose/kafka-bootstrap.env

export KAFKA_KEYSTORE_PASSWORD
openssl pkcs12 -export -in runtime/certs/kafka.crt -inkey runtime/certs/kafka.key \
  -certfile runtime/certs/ca.crt -passout env:KAFKA_KEYSTORE_PASSWORD -out runtime/compose/kafka.p12

cat > runtime/compose/kafka.properties <<PROPERTIES
node.id=1
process.roles=broker,controller
listeners=SASL_SSL://:9093,CONTROLLER://127.0.0.1:9094
advertised.listeners=SASL_SSL://kafka:9093
listener.security.protocol.map=SASL_SSL:SASL_SSL,CONTROLLER:PLAINTEXT
inter.broker.listener.name=SASL_SSL
controller.listener.names=CONTROLLER
controller.quorum.voters=1@localhost:9094
sasl.enabled.mechanisms=SCRAM-SHA-512
sasl.mechanism.inter.broker.protocol=SCRAM-SHA-512
listener.name.sasl_ssl.scram-sha-512.sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required username="aegis_broker" password="$KAFKA_BROKER_PASSWORD";
ssl.keystore.type=PKCS12
ssl.keystore.location=/run/aegis/kafka.p12
ssl.keystore.password=$KAFKA_KEYSTORE_PASSWORD
ssl.key.password=$KAFKA_KEYSTORE_PASSWORD
ssl.truststore.type=PEM
ssl.truststore.location=/run/aegis/ca.crt
ssl.protocol=TLSv1.3
ssl.enabled.protocols=TLSv1.3
authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
super.users=User:aegis_broker;User:ANONYMOUS
allow.everyone.if.no.acl.found=false
auto.create.topics.enable=false
log.dirs=/var/lib/kafka/data
offsets.topic.replication.factor=1
offsets.topic.num.partitions=1
transaction.state.log.replication.factor=1
transaction.state.log.min.isr=1
PROPERTIES

cat > runtime/compose/kafka-admin.properties <<PROPERTIES
security.protocol=SASL_SSL
sasl.mechanism=SCRAM-SHA-512
sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required username="aegis_broker" password="$KAFKA_BROKER_PASSWORD";
ssl.truststore.type=PEM
ssl.truststore.location=/run/aegis/ca.crt
ssl.protocol=TLSv1.3
ssl.enabled.protocols=TLSv1.3
PROPERTIES

setfacl -m u:1000:r-- runtime/compose/kafka.{p12,properties} runtime/compose/kafka-admin.properties
printf 'Initialized ignored Compose inputs in runtime/compose.\n'
