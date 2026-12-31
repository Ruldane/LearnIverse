# Keycloak with its choices made at build time, so it starts faster and cannot be reconfigured by accident.
FROM quay.io/keycloak/keycloak:26.8.4@sha256:d6fa62cdbf02f731d58ecc23d26dc90d3696a7bd839d6452189ad19b454bb165
# One node, so no cluster. The path is the same in front of the proxy and behind it.
ENV KC_DB=postgres KC_CACHE=local KC_HEALTH_ENABLED=true KC_HTTP_RELATIVE_PATH=/identity
RUN /opt/keycloak/bin/kc.sh build
COPY theme /opt/keycloak/themes/learniverse/login
COPY --chmod=0755 start.sh apply.sh /opt/learniverse/
COPY realm.json assistant.json client.json profile.json /opt/learniverse/
ENTRYPOINT ["/opt/learniverse/start.sh"]
