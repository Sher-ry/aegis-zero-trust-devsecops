#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
source scripts/env.sh
source runtime/compose/lab.env
export KUBECONFIG="$PWD/runtime/aegis.kubeconfig"

kind load docker-image --name aegis aegis-api:1.0.0 aegis-worker:1.0.0

broker=$(docker compose --env-file runtime/compose/lab.env -f docker/docker-compose.hardened.yml ps -q kafka)
broker_ip=$(docker inspect --format '{{with index .NetworkSettings.Networks "kind"}}{{.IPAddress}}{{end}}' "$broker")
if [[ -z "$broker_ip" ]]; then
  docker network connect kind "$broker"
  broker_ip=$(docker inspect --format '{{(index .NetworkSettings.Networks "kind").IPAddress}}' "$broker")
fi

kubectl apply -f k8s/manifests/00-namespace-pss.yaml \
  -f k8s/manifests/01-rbac.yaml -f k8s/manifests/02-network-policies.yaml \
  -f k8s/manifests/03-runtimeclass.yaml -f k8s/manifests/06-api-service.yaml

kubectl -n aegis-prod create secret generic aegis-api-tls --dry-run=client -o yaml \
  --from-file=runtime/certs/ca.crt --from-file=runtime/certs/server.crt --from-file=runtime/certs/server.key \
  | kubectl apply --server-side -f -
kubectl -n aegis-prod create configmap aegis-stream-ca --dry-run=client -o yaml \
  --from-file=runtime/certs/ca.crt | kubectl apply -f -
# Pass sensitive values over stdin so they stay out of kubectl's command arguments.
printf 'AEGIS_KAFKA_BOOTSTRAP=kafka:9093\nAEGIS_KAFKA_USER=aegis_worker\nAEGIS_KAFKA_PASSWORD=%s\nAEGIS_EVENT_SIGNING_KEY=%s\n' \
  "$KAFKA_WORKER_PASSWORD" "$AEGIS_EVENT_SIGNING_KEY" \
  | kubectl -n aegis-prod create secret generic aegis-worker-stream --dry-run=client -o yaml \
    --from-env-file=/dev/stdin | kubectl apply --server-side -f -

# Use the node runtime for this local kind cluster. The production manifest keeps its RuntimeClass.
kubectl patch --local -f k8s/manifests/04-api-deployment.yaml --type=strategic -o yaml -p '
spec:
  template:
    spec:
      runtimeClassName: null
      containers:
        - name: aegis-api
          image: aegis-api:1.0.0
          imagePullPolicy: Never
          env:
            - name: AEGIS_OPA_URL
              value: http://127.0.0.1:8181
' | kubectl apply -f -

kubectl patch --local -f k8s/manifests/05-worker-deployment.yaml --type=strategic -o yaml -p "
spec:
  template:
    spec:
      hostAliases:
        - ip: \"$broker_ip\"
          hostnames: [kafka]
      containers:
        - name: aegis-worker
          image: aegis-worker:1.0.0
          imagePullPolicy: Never
          env:
            - name: AEGIS_KAFKA_GROUP
              value: aegis-security-workers-kind
" | kubectl apply -f -

kubectl apply -f - <<POLICY
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: aegis-kind-worker-broker
  namespace: aegis-prod
spec:
  podSelector:
    matchLabels:
      app: aegis-worker
  policyTypes: [Egress]
  egress:
    - to:
        - ipBlock:
            cidr: $broker_ip/32
      ports:
        - protocol: TCP
          port: 9093
POLICY

kubectl -n aegis-prod rollout status deployment/aegis-api --timeout=180s
kubectl -n aegis-prod rollout status deployment/aegis-worker --timeout=180s
