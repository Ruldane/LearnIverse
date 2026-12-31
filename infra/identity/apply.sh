#!/bin/bash
# Bring the realm to the content of this folder. Safe to run again: accounts and their identifiers are kept.
set -euo pipefail
cd /opt/learniverse
realm=learniverse

kc() { /opt/keycloak/bin/kcadm.sh "$@" --config /tmp/kcadm.config; }

KC_CLI_PASSWORD=$KC_BOOTSTRAP_ADMIN_PASSWORD kc config credentials \
  --server http://127.0.0.1:8080/identity --realm master --user admin 2>/dev/null

kc get "realms/$realm" --fields realm >/dev/null 2>&1 || kc create realms -s realm=$realm -s enabled=true
kc update "realms/$realm" -f realm.json
kc update users/profile -r $realm -f profile.json

id_of() { kc get "$1" -r $realm -q "$2=$3" -q exact=true --fields id --format csv --noquotes; }

client=$(id_of clients clientId learniverse-web)
if [ -z "$client" ]; then
  kc create clients -r $realm -s clientId=learniverse-web
  client=$(id_of clients clientId learniverse-web)
fi
# The secret goes through the standard input, not through the list of processes.
secret=$(</run/secrets/identity_client_secret)
sed -e "s|@PUBLIC_URL@|$PUBLIC_URL|g" -e "s|@SECRET@|$secret|" client.json | kc update "clients/$client" -r $realm -f -

# Fictional people, one password known by this computer only. Never where real people sign in.
if [ "${DEMO_ACCOUNTS:-false}" = true ]; then
  password=$(</run/secrets/identity_demo_password)
  for name in demo-parent demo-teacher; do
    [ -n "$(id_of users username $name)" ] || kc create users -r $realm -s username=$name -s enabled=true
    printf '{"type":"password","temporary":false,"value":"%s"}' "$password" |
      kc update "users/$(id_of users username $name)/reset-password" -r $realm -f - -n
  done
fi
rm -f /tmp/kcadm.config
echo "realm $realm applied"
