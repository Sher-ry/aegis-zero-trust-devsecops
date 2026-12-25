# Arch Linux Deployment and Verification

This runbook resumes the configured Aegis lab at `/home/sherry/SSDD_labFinal` after a reboot. It uses the existing Docker images, kind cluster, certificates, Terraform state, and `runtime/admission/` fixtures. For a new checkout, complete the [initial container lab setup](../README.md#4-start-the-container-lab) first.

## Startup and Provisioning

Use one Bash session so that `KUBECONFIG`, `api`, and `ca` remain available.

### Bash and Docker

From Fish, enter Bash before running the remaining commands.

<!-- command: open-bash -->

```bash
bash
```

<!-- command: start-docker -->

```bash
cd /home/sherry/SSDD_labFinal
source scripts/env.sh
umask 077
mkdir -p runtime/manual-demo/zap

sudo systemctl start docker
docker info --format 'Docker {{.ServerVersion}}'
```

If the Docker socket returns *permission denied*, restore access for your workstation account and retry.

<!-- command: docker-access -->

```bash
sudo setfacl -m "u:$(id -un):rw" /var/run/docker.sock
docker info --format 'Docker {{.ServerVersion}}'
```

### kind, Vault, and Terraform

<!-- command: start-kind-vault -->

```bash
export KUBECONFIG="$PWD/runtime/aegis.kubeconfig"
docker start aegis-control-plane

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml up -d --wait vault

kubectl wait --for=condition=Ready node/aegis-control-plane --timeout=120s
```

Wait for `condition met`. Apply with the existing local state file.

<!-- command: apply-terraform -->

```bash
source runtime/compose/lab.env
export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"
export TF_VAR_vault_address=http://127.0.0.1:18200
export TF_VAR_kubeconfig_path="$KUBECONFIG"
export TF_VAR_redis_acl_password="$REDIS_PASSWORD"
export TF_VAR_kafka_scram_password="$KAFKA_PRODUCER_PASSWORD"

terraform -chdir=iac apply -no-color -state=../runtime/aegis.tfstate \
  | tee runtime/manual-demo/terraform.txt
```

If Terraform prompts for approval, confirm the plan shows **0 to destroy**, then type `yes` and press Enter. Wait for **Apply complete**. The resource counts depend on what Terraform had to restore.

### Compose Services and Workloads

<!-- command: start-services -->

```bash
unset VAULT_TOKEN TF_VAR_redis_acl_password TF_VAR_kafka_scram_password

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml up -d --no-build --wait --wait-timeout 180

docker start aegis-falco

kubectl -n aegis-prod rollout status deployment/aegis-api --timeout=120s
kubectl -n aegis-prod rollout status deployment/aegis-worker --timeout=120s

api=https://localhost:8443
ca="$PWD/runtime/certs/ca.crt"
```

### Grafana Authentication

The [Aegis dashboard](http://127.0.0.1:13000/d/aegis-secops-main/aegis-zero-trust-security-and-siem-overview) uses the `admin` account and the Grafana password stored in the local Compose environment file.

<!-- command: grafana-password -->

```bash
sed -n 's/^GRAFANA_PASSWORD=//p' runtime/compose/lab.env
```

### Passive API and Image Scans

ZAP runs the configured passive baseline. Hadolint checks both Dockerfiles, and Trivy scans both local images against its cached database. The scan outputs are saved under `runtime/manual-demo/`.

<!-- command: prepare-scans -->

```bash
docker run --rm --network aegis-platform_edge_net \
  -v "$PWD/runtime/manual-demo/zap:/zap/wrk" \
  -v "$PWD/ci/zap-passive-lab.yml:/zap/plan.yml:ro" \
  zaproxy/zap-stable:2.17.1 zap.sh -cmd -autorun /zap/plan.yml

hadolint docker/Dockerfile.api docker/Dockerfile.worker

trivy image --image-src docker --skip-db-update --scanners vuln \
  --severity HIGH,CRITICAL --format json \
  --output runtime/manual-demo/trivy-api.json aegis-api:1.0.0

trivy image --image-src docker --skip-db-update --scanners vuln \
  --severity HIGH,CRITICAL --format json \
  --output runtime/manual-demo/trivy-worker.json aegis-worker:1.0.0
```

## Verification

### Gateway and Pod Health

The health response reports the Vault, Redis, Kafka, and OPA integration modes. The `aegis-prod` namespace should contain two API pods and one worker pod, each `1/1` Ready.

<!-- command: live-health -->

```bash
curl -fsS --cacert "$ca" "$api/health" | jq
kubectl -n aegis-prod get pods
```

### Ledger Access Control

An unauthenticated ledger request returns HTTP `401`.

<!-- command: anonymous-ledger -->

```bash
curl -sS --cacert "$ca" -o /dev/null \
  -w 'Anonymous ledger request: HTTP %{http_code}\n' \
  "$api/api/v1/ledger/records"
```

Run the password prompt separately before submitting the login request. The credential is in the [demo auditor account definition](../src/services/app.py#L130-L133).

<!-- command: auditor-prompt -->

```bash
read -rsp 'Demo auditor password: ' AUDITOR_PASSWORD
```

The login response is saved to `runtime/manual-demo/session.json` for the authenticated requests.

<!-- command: auditor-login -->

```bash
printf '\n'
printf '{"username":"auditor","password":"%s"}' "$AUDITOR_PASSWORD" |
  curl -fsS --cacert "$ca" -H 'Content-Type: application/json' \
    --data-binary @- "$api/api/v1/auth/token" \
    > runtime/manual-demo/session.json

unset AUDITOR_PASSWORD
jq -r '"Signed in as " + .role' runtime/manual-demo/session.json
```

The auditor session receives HTTP `200` for the internal read and HTTP `403` for the restricted read under the OPA policy.

<!-- command: ledger-reads -->

```bash
curl -sS --cacert "$ca" \
  -H @<(jq -er '"Authorization: Bearer " + .access_token' runtime/manual-demo/session.json) \
  -o /dev/null -w 'Internal ledger: HTTP %{http_code}\n' \
  "$api/api/v1/ledger/records?classification=internal"

curl -sS --cacert "$ca" \
  -H @<(jq -er '"Authorization: Bearer " + .access_token' runtime/manual-demo/session.json) \
  -o /dev/null -w 'Restricted ledger: HTTP %{http_code}\n' \
  "$api/api/v1/ledger/records?classification=restricted"
```

### Loki Events

In Grafana **Explore**, select the **Loki** data source, switch the query editor to **Code**, and use **Last 15 minutes** as the time range. Replace the entire editor contents with this LogQL query and select **Run query**.

<!-- command: loki-query -->

```logql
{job="aegis-siem-leef"} |= "OPA_POLICY_DENY"
```

The matching records include the gateway's `OPA_POLICY_DENY` and the worker's `AI_STREAM_SCORED` with `event=OPA_POLICY_DENY`.

### Kubernetes Admission

The server-side dry runs are expected to return policy denials. PSS reports `violates PodSecurity`, Kyverno reports `aegis-require-run-as-nonroot`, and Gatekeeper reports `aegis-restricted-pod-policy`.

<!-- command: check-pss -->

```bash
kubectl create --dry-run=server -f runtime/admission/pss-valid-schema.json
```

<!-- command: check-kyverno -->

```bash
kubectl create --dry-run=server -f runtime/admission/kyverno.json
```

<!-- command: check-gatekeeper -->

```bash
kubectl create --dry-run=server -f runtime/admission/gatekeeper-quota.json
```

### Terraform and Falco Results

The Terraform summary includes the apply result, namespace, Vault policy name, and Transit key name.

<!-- command: show-terraform -->

```bash
grep -E '^(Apply complete!|namespace_name|vault_policy_name|vault_transit_key_name)' \
  runtime/manual-demo/terraform.txt
```

The no-op shell canary produces a `Critical` Falco event named `Shell Spawned in Aegis Container`. The log query can be retried if capture is still in progress.

<!-- command: show-falco -->

```bash
falco_since=$(date -u +%Y-%m-%dT%H:%M:%SZ)

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml exec -T api /bin/sh -c ':'

docker logs --since "$falco_since" aegis-falco 2>&1 |
  jq -Rc 'fromjson? | select(.rule == "Shell Spawned in Aegis Container") |
    {time, rule, priority}'
```

### ZAP and Trivy Results

These commands summarize alert types from the ZAP report and vulnerability counts from the two Trivy reports.

<!-- command: show-scans -->

```bash
jq -r '.site[]?.alerts[]? | "\(.riskdesc) — \(.name) (\(.count) responses)"' \
  runtime/manual-demo/zap/zap_passive.json

jq -r '[.Results[]?.Vulnerabilities[]?] as $findings |
  "\(.ArtifactName) — High: \($findings | map(select(.Severity == "HIGH")) | length), Critical: \($findings | map(select(.Severity == "CRITICAL")) | length), listed fixes: \($findings | map(select((.FixedVersion // "") != "")) | length)"' \
  runtime/manual-demo/trivy-api.json runtime/manual-demo/trivy-worker.json
```

## Shutdown

Delete the temporary auditor session, then stop the lab services.

<!-- command: stop-lab -->

```bash
rm -f runtime/manual-demo/session.json

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml stop

docker stop aegis-control-plane aegis-falco
```
