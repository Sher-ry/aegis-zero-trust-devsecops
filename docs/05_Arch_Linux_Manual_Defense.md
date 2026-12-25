# Manual Live Defense on Arch Linux

This walkthrough starts the configured Aegis lab at `/home/sherry/SSDD_labFinal` after a reboot. It uses the existing Docker images, kind cluster, certificates, Terraform state, and `runtime/admission/` fixtures. For a new checkout, complete the [initial container lab setup](../README.md#4-start-the-container-lab) first.

## Before sharing your screen

Start about ten minutes before the defense. Use the same Bash terminal throughout so that `KUBECONFIG`, `api`, and `ca` remain available.

### 1. Open Bash and start Docker

If your terminal is using Fish, type `bash` by itself and press Enter.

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

### 2. Start kind and Vault, then apply Terraform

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

### 3. Start the remaining services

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

### 4. Sign in to Grafana and prepare the scans

1. Open the [Aegis dashboard](http://127.0.0.1:13000/d/aegis-secops-main/aegis-zero-trust-security-and-siem-overview) in the browser.
2. If prompted, enter `admin` and the local Grafana password, then click **Log in**. To look up the password, open a separate terminal in the project folder, run the command below, and close that terminal before sharing.
3. Leave the dashboard tab open and return to the demo terminal.

<!-- command: grafana-password -->

```bash
sed -n 's/^GRAFANA_PASSWORD=//p' runtime/compose/lab.env
```

Run the passive ZAP baseline, Dockerfile lint, and both local image scans. Wait for ZAP to print **Automation plan succeeded** and for the Trivy commands to finish.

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

## During the defense

### Minute 0–1 · Show the running platform

Share the terminal and run:

<!-- command: live-health -->

```bash
curl -fsS --cacert "$ca" "$api/health" | jq
kubectl -n aegis-prod get pods
```

Point to `vault_mode`, `redis_mode`, `kafka_mode`, and `opa_last_engine`. Show the two API pods and one worker, each **1/1 Ready**.

### Minute 1–3 · Show HTTP 401, 200, and 403

Make the anonymous request first. Point to **401** and explain that the gateway requires an authentication token for the ledger.

<!-- command: anonymous-ledger -->

```bash
curl -sS --cacert "$ca" -o /dev/null \
  -w 'Anonymous ledger request: HTTP %{http_code}\n' \
  "$api/api/v1/ledger/records"
```

Run the next line by itself. Enter the local demo auditor password at the hidden prompt and press Enter. The demo credential is in the [auditor account definition](../src/services/app.py#L130-L133).

<!-- command: auditor-prompt -->

```bash
read -rsp 'Demo auditor password: ' AUDITOR_PASSWORD
```

Paste the login commands, then point to **Signed in as auditor**.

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

Read both classifications with the same auditor session. Point to **200** for the internal read and **403** for the restricted read. Explain that OPA denies the restricted read.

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

### Minute 3–4 · Follow the denial in Grafana and Loki

1. Switch to the **Aegis dashboard** tab. Click the blue refresh arrow and point to **OPA Policy Denials**.
2. Click **Explore** in the left sidebar. Select **Loki** in the data source menu at the top.
3. Click **Code** next to **Builder**. Click inside the editor, press **Ctrl+A**, and replace the entire query with the line below. Keep **Code** selected.
4. Click the clock in the top toolbar and choose **Last 15 minutes**. Click the blue circular arrow to run the query.
5. Scroll to **Logs**. If the records are still arriving, wait five seconds and click the arrow again.
6. Show the newest `OPA_POLICY_DENY` entry from the gateway. Then show `AI_STREAM_SCORED` with `event=OPA_POLICY_DENY` in the same line. Explain that the gateway publishes to Kafka, the worker scores the event, and Promtail ships the records to Loki.

<!-- command: loki-query -->

```logql
{job="aegis-siem-leef"} |= "OPA_POLICY_DENY"
```

### Minute 4–5 · Show Kubernetes admission denials

Switch back to the terminal and run these one at a time. The server-side dry runs evaluate the policies without creating the test workloads.

<!-- command: check-pss -->

```bash
kubectl create --dry-run=server -f runtime/admission/pss-valid-schema.json
```

Point to **violates PodSecurity**.

<!-- command: check-kyverno -->

```bash
kubectl create --dry-run=server -f runtime/admission/kyverno.json
```

Point to **aegis-require-run-as-nonroot**.

<!-- command: check-gatekeeper -->

```bash
kubectl create --dry-run=server -f runtime/admission/gatekeeper-quota.json
```

Point to **aegis-restricted-pod-policy**.

### Minute 5–6 · Show Terraform and a live Falco alert

<!-- command: show-terraform -->

```bash
grep -E '^(Apply complete!|namespace_name|vault_policy_name|vault_transit_key_name)' \
  runtime/manual-demo/terraform.txt
```

Point to **Apply complete**, `aegis-prod`, and `aegis-dek`. Then run the harmless Falco canary.

<!-- command: show-falco -->

```bash
falco_since=$(date -u +%Y-%m-%dT%H:%M:%SZ)

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml exec -T api /bin/sh -c ':'

docker logs --since "$falco_since" aegis-falco 2>&1 |
  jq -Rc 'fromjson? | select(.rule == "Shell Spawned in Aegis Container") |
    {time, rule, priority}'
```

If the last command is empty, wait a few seconds and repeat just the `docker logs` command. Point to the **Critical** canary alert.

### Minute 6–7 · Show the passive ZAP and Trivy results

<!-- command: show-scans -->

```bash
jq -r '.site[]?.alerts[]? | "\(.riskdesc) — \(.name) (\(.count) responses)"' \
  runtime/manual-demo/zap/zap_passive.json

jq -r '[.Results[]?.Vulnerabilities[]?] as $findings |
  "\(.ArtifactName) — High: \($findings | map(select(.Severity == "HIGH")) | length), Critical: \($findings | map(select(.Severity == "CRITICAL")) | length), listed fixes: \($findings | map(select((.FixedVersion // "") != "")) | length)"' \
  runtime/manual-demo/trivy-api.json runtime/manual-demo/trivy-worker.json
```

Read the actual results on screen. The earlier lab run reported one informational ZAP alert type and 53 High, 0 Critical, and 0 listed fixes per image.

## After the defense

Delete the temporary auditor session, then stop the lab services.

<!-- command: stop-lab -->

```bash
rm -f runtime/manual-demo/session.json

docker compose --env-file runtime/compose/lab.env \
  -f docker/docker-compose.hardened.yml stop

docker stop aegis-control-plane aegis-falco
```
