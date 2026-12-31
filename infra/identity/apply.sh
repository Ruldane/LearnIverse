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

# A page can ask for one of these actions without any password for five minutes. A child who sits in front of the
# account of an adult could then change the password or add a second factor. Nothing here uses them.
for action in $(kc get authentication/required-actions -r $realm --fields alias,enabled --format csv --noquotes | sed -n 's/,true$//p'); do
  kc update "authentication/required-actions/$action" -r $realm -s enabled=false
done

id_of() { kc get "$1" -r $realm -q "$2=$3" -q exact=true --fields id --format csv --noquotes; }

client=$(id_of clients clientId learniverse-web)
if [ -z "$client" ]; then
  kc create clients -r $realm -s clientId=learniverse-web
  client=$(id_of clients clientId learniverse-web)
fi
# The secret goes through the standard input, not through the list of processes.
secret=$(</run/secrets/identity_client_secret)
sed -e "s|@PUBLIC_URL@|$PUBLIC_URL|g" -e "s|@SECRET@|$secret|" client.json | kc update "clients/$client" -r $realm -f -

# Clients that Keycloak adds by itself. One of them accepts a password without any page. Nothing here uses them.
for name in account account-console admin-cli security-admin-console; do
  kc update "clients/$(id_of clients clientId $name)" -r $realm -s enabled=false
done

# The rights that an assistant can ask for. The same names as in the catalog of actions.
for scope in lesson:read practice:use profile:read teacher:read teacher:write; do
  kc get client-scopes -r $realm --fields name --format csv --noquotes | grep -qx "$scope" ||
    kc create client-scopes -r $realm -s name="$scope" -s protocol=openid-connect \
      -s 'attributes={"include.in.token.scope":"true","display.on.consent.screen":"false"}'
done

# The normal page skips the password when the browser remembers the adult. A child could then connect an assistant.
flow_id() { kc get authentication/flows -r $realm --fields alias,id --format csv --noquotes | sed -n 's/^always-ask-password,//p'; }
if [ -z "$(flow_id)" ]; then
  kc create authentication/flows -r $realm -s alias=always-ask-password -s providerId=basic-flow -s topLevel=true -s builtIn=false
  kc create authentication/flows/always-ask-password/executions/execution -r $realm -s provider=auth-username-password-form
fi
step=$(kc get authentication/flows/always-ask-password/executions -r $realm --fields id --format csv --noquotes)
kc update authentication/flows/always-ask-password/executions -r $realm -n -b "{\"id\":\"$step\",\"requirement\":\"REQUIRED\"}"

# Made again each time: an update would keep old scopes and mappers. No account or open token depends on it.
assistant=$(id_of clients clientId learniverse-assistant)
[ -z "$assistant" ] || kc delete "clients/$assistant" -r $realm
sed -e "s|@PUBLIC_URL@|$PUBLIC_URL|g" -e "s|@PASSWORD_FLOW@|$(flow_id)|" assistant.json | kc create clients -r $realm -f -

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
