#!/usr/bin/env bash
set -euo pipefail

source /home/sherry/SSDD_labFinal/scripts/env.sh
CERT_DIR="$PROJECT_ROOT/runtime/certs"
mkdir -p "$CERT_DIR"

echo "[certs] Generating internal Certificate Authority (ECDSA P-384)..."
openssl ecparam -name secp384r1 -genkey -noout -out "$CERT_DIR/ca.key"
openssl req -x509 -new -nodes -key "$CERT_DIR/ca.key" -sha384 -days 365 \
  -subj "/C=PK/ST=ICT/L=Islamabad/O=COMSATS University Islamabad/OU=CYC386 Aegis Platform/CN=Aegis Internal Root CA" \
  -out "$CERT_DIR/ca.crt"

cat > "$CERT_DIR/san.cnf" <<'EOF'
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = PK
ST = ICT
L = Islamabad
O = COMSATS University Islamabad
OU = CYC386 Aegis Platform
CN = localhost

[v3_req]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
DNS.2 = aegis-api
DNS.3 = redis-tls
DNS.4 = kafka
DNS.5 = vault
DNS.6 = opa
IP.1 = 127.0.0.1
IP.2 = ::1
EOF

for svc in server client redis kafka; do
  echo "[certs] Generating certificate for ${svc}..."
  openssl ecparam -name secp384r1 -genkey -noout -out "$CERT_DIR/${svc}.key"
  openssl req -new -key "$CERT_DIR/${svc}.key" -config "$CERT_DIR/san.cnf" -out "$CERT_DIR/${svc}.csr"
  openssl x509 -req -in "$CERT_DIR/${svc}.csr" -CA "$CERT_DIR/ca.crt" -CAkey "$CERT_DIR/ca.key" \
    -CAcreateserial -out "$CERT_DIR/${svc}.crt" -days 365 -sha384 \
    -extfile "$CERT_DIR/san.cnf" -extensions v3_req
  rm -f "$CERT_DIR/${svc}.csr"
  chmod 600 "$CERT_DIR/${svc}.key"
  chmod 644 "$CERT_DIR/${svc}.crt"
done

chmod 600 "$CERT_DIR/ca.key"
chmod 644 "$CERT_DIR/ca.crt"
rm -f "$CERT_DIR/san.cnf" "$CERT_DIR/ca.srl"

echo "[certs] TLS 1.3 certificates ready in $CERT_DIR"
