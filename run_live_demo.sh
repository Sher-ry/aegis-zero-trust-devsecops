#!/usr/bin/env bash
set -euo pipefail

# Interactive live defense launcher (with --batch option for CI/verification).
# Starts TLS 1.3 Redis, HashiCorp Vault (dev), OPA server, and FastAPI Gateway
# with the minimalistic Live Defense Web Console at http://127.0.0.1:18080/.
#
# Usage:
#   ./run_live_demo.sh              Start all 4 daemons, open console in browser, keep running (Ctrl+C to stop)
#   ./run_live_demo.sh --no-browser Same as above, without auto-opening a browser window
#   ./run_live_demo.sh --batch      Run 11-scenario automated simulation, print summary, and exit
#   ./run_live_demo.sh --stop       Stop any lingering demo processes

source /home/sherry/SSDD_labFinal/scripts/env.sh
cd "$PROJECT_ROOT"
PID_DIR="$PROJECT_ROOT/runtime/pids"
mkdir -p "$PID_DIR"

MODE="interactive"
OPEN_BROWSER=1
for arg in "$@"; do
  case "$arg" in
    --batch|--once) MODE="batch" ;;
    --no-browser) OPEN_BROWSER=0 ;;
    --stop) MODE="stop" ;;
    -h|--help)
      echo "Usage: ./run_live_demo.sh [--no-browser | --batch | --stop]"
      exit 0
      ;;
  esac
done

stop_stale() {
  # Terminate any stale PID files recorded by previous runs
  for pf in "$PID_DIR"/*.pid; do
    [[ -f "$pf" ]] || continue
    pid="$(cat "$pf" 2>/dev/null || true)"
    if [[ -n "$pid" && "$pid" != "$$" && "$pid" != "$PPID" ]]; then
      kill "$pid" 2>/dev/null || true
    fi
    rm -f "$pf"
  done

  # Terminate older instances by command line or setproctitle (Redis rewrites argv[0] to host:port)
  pkill -f "uvicorn src.services.app:app --host 127.0.0.1 --port 18080" 2>/dev/null || true
  pkill -f "redis-server.*--tls-port 16379" 2>/dev/null || true
  pkill -f "redis-server 127\\.0\\.0\\.1:16379" 2>/dev/null || true
  pkill -f "vault server -dev.*18200" 2>/dev/null || true
  pkill -f "opa run --server --addr 127.0.0.1:18181" 2>/dev/null || true

  # Stop any older run_live_demo.sh wrapper processes (excluding current shell & parent)
  for old_pid in $(pgrep -f "bash.*run_live_demo\\.sh" 2>/dev/null || true); do
    if [[ "$old_pid" != "$$" && "$old_pid" != "$PPID" ]]; then
      kill "$old_pid" 2>/dev/null || true
    fi
  done
}

if [[ "$MODE" == "stop" ]]; then
  echo "[demo] Stopping any running Aegis demo daemons..."
  stop_stale
  exit 0
fi

if [[ ! -f "$PROJECT_ROOT/runtime/certs/ca.crt" ]]; then
  "$PROJECT_ROOT/scripts/generate_certs.sh"
fi

stop_stale
sleep 0.4

REDIS_PASS="AegisRedisLive!2026"
VAULT_TOKEN="aegis-dev-root-token"
PIDS=()

cleanup() {
  echo ""
  echo "[demo] Stopping background daemons..."
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
  rm -f "$PID_DIR"/*.pid
}
trap cleanup EXIT INT TERM

echo "[demo] Starting TLS 1.3 Redis on 127.0.0.1:16379..."
redis-server \
  --port 0 \
  --tls-port 16379 \
  --bind 127.0.0.1 \
  --tls-cert-file "$PROJECT_ROOT/runtime/certs/redis.crt" \
  --tls-key-file "$PROJECT_ROOT/runtime/certs/redis.key" \
  --tls-ca-cert-file "$PROJECT_ROOT/runtime/certs/ca.crt" \
  --tls-auth-clients no \
  --tls-protocols TLSv1.3 \
  --user aegis_svc on ">${REDIS_PASS}" "~*" "&*" "+@all" \
  --user default off \
  --dir "$PROJECT_ROOT/runtime/data" \
  --save "" \
  --appendonly no \
  --loglevel warning \
  > "$PROJECT_ROOT/runtime/logs/redis.log" 2>&1 &
echo "$!" > "$PID_DIR/redis.pid"
PIDS+=("$!")

echo "[demo] Starting HashiCorp Vault (dev) on 127.0.0.1:18200..."
vault server -dev \
  -dev-root-token-id="$VAULT_TOKEN" \
  -dev-listen-address="127.0.0.1:18200" \
  > "$PROJECT_ROOT/runtime/logs/vault.log" 2>&1 &
echo "$!" > "$PID_DIR/vault.pid"
PIDS+=("$!")

echo "[demo] Starting Open Policy Agent (OPA) server on 127.0.0.1:18181..."
opa run --server --addr "127.0.0.1:18181" "$PROJECT_ROOT/src/security/policies/authz.rego" \
  > "$PROJECT_ROOT/runtime/logs/opa.log" 2>&1 &
echo "$!" > "$PID_DIR/opa.pid"
PIDS+=("$!")

# Wait up to 8s for Vault/OPA readiness
for _ in $(seq 1 20); do
  if curl -sf "http://127.0.0.1:18181/health" >/dev/null && curl -sf "http://127.0.0.1:18200/v1/sys/health" >/dev/null; then
    break
  fi
  sleep 0.4
done

export AEGIS_VAULT_ADDR="http://127.0.0.1:18200"
export AEGIS_VAULT_TOKEN="$VAULT_TOKEN"
export AEGIS_OPA_URL="http://127.0.0.1:18181"
export AEGIS_REDIS_HOST="127.0.0.1"
export AEGIS_REDIS_PORT="16379"
export AEGIS_REDIS_USER="aegis_svc"
export AEGIS_REDIS_PASSWORD="$REDIS_PASS"
export AEGIS_SELF_URL="http://127.0.0.1:18080"
export AEGIS_DEMO_CONSOLE_ENABLED="1"
export PYTHONPATH="$PROJECT_ROOT"

echo "[demo] Starting Aegis FastAPI Gateway & Web Console on 127.0.0.1:18080..."
uvicorn src.services.app:app --host 127.0.0.1 --port 18080 --no-server-header \
  > "$PROJECT_ROOT/runtime/logs/api.log" 2>&1 &
echo "$!" > "$PID_DIR/api.pid"
PIDS+=("$!")

for _ in $(seq 1 30); do
  if curl -sf http://127.0.0.1:18080/health >/dev/null; then
    break
  fi
  sleep 0.4
done

echo "[demo] Runtime health:"
curl -s http://127.0.0.1:18080/health | jq .

echo "[demo] Executing initial 11-scenario Red Team vs Blue Team warm-up..."
python -m src.demo.red_blue_simulation http://127.0.0.1:18080

echo "[demo] Sample IBM QRadar LEEF 2.0 events (last 5 lines):"
tail -n 5 "$PROJECT_ROOT/runtime/logs/qradar_leef.log" || true

if [[ "$MODE" == "batch" ]]; then
  exit 0
fi

# Reset demo attacker IPs so every button in the interactive console starts unquarantined
curl -sf -X POST http://127.0.0.1:18080/api/v1/demo/reset-quarantine >/dev/null || true

echo ""
echo "=================================================================="
echo " Aegis Zero-Trust Live Defense Stack is RUNNING"
echo "------------------------------------------------------------------"
echo " Interactive Web Console : http://127.0.0.1:18080/"
echo " OpenAPI Documentation   : http://127.0.0.1:18080/docs"
echo " Prometheus Metrics      : http://127.0.0.1:18080/metrics"
echo " Health Check            : http://127.0.0.1:18080/health"
echo "------------------------------------------------------------------"
echo " Press Ctrl+C to stop all 4 daemons cleanly."
echo "=================================================================="
echo ""

if [[ "$OPEN_BROWSER" -eq 1 && -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]] && command -v xdg-open >/dev/null 2>&1; then
  (xdg-open "http://127.0.0.1:18080/" >/dev/null 2>&1 || true) &
fi

# Keep running in the foreground and stream live HTTP & QRadar LEEF logs
tail -n 0 -f "$PROJECT_ROOT/runtime/logs/qradar_leef.log" "$PROJECT_ROOT/runtime/logs/api.log"
