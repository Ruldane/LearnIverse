#!/bin/bash
# Start Keycloak, then apply our settings. The container is healthy only once both are done.
set -euo pipefail

# Keycloak reads passwords from its environment only. They are set here, never in compose.yaml.
KC_DB_PASSWORD=$(</run/secrets/postgres_identity_password)
# Used by the very first start only. See docs/data/identity.md to change it later.
KC_BOOTSTRAP_ADMIN_PASSWORD=$(</run/secrets/identity_admin_password)
export KC_DB_PASSWORD KC_BOOTSTRAP_ADMIN_PASSWORD

rm -f /tmp/applied
/opt/keycloak/bin/kc.sh start --optimized &
server=$!
trap 'kill -TERM "$server"; wait "$server"' TERM INT

until { printf 'HEAD /identity/health/ready HTTP/1.0\r\n\r\n' >&3; grep -q ' 200 ' <&3; } 3<>/dev/tcp/127.0.0.1/9000; do
  kill -0 "$server"
  sleep 1
done 2>/dev/null

/opt/learniverse/apply.sh
touch /tmp/applied
wait "$server"
