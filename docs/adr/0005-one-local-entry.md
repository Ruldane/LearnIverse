# 0005: One local entry, declared networks, web tooling

- Date: 2026-12-31
- State: Accepted
- Ticket: T01-c

## Context

Blueprint card [s19](../../references/blueprint/v1/s19.md) gives the only published port to `edge`, `127.0.0.1:8080`. On the
first machine, another project already holds 8080 and one automatic Docker range was left (measured). Card
[s08](../../references/blueprint/v1/s08.md) puts every business route under `/api/v1`.

## Options

1. Fixed port and automatic ranges, as in the blueprint example. It cannot start on the first machine.
2. Port and ranges with defaults, changed in `.env` when they collide.

For the import rules of React: rules written in ESLint, our own reader as in [0004](0004-checks-container.md), or
dependency-cruiser. The last one states directions and cycles directly and reads TypeScript.

## Decision

- Option 2: `EDGE_PORT`, `APP_SUBNET`, `EDGE_SUBNET`. Defaults are 8080, `10.213.77.0/26` and `10.213.77.64/29`.
- `app_net` is internal: a service on it has no way out. `edge` alone is on `edge_net`, needed to publish a port.
- `edge` keeps `/api/v1` unchanged for the API. It only maps `/api/health/live` to the probe `/health/live`.
- `edge` does not wait for `api`. When the API is down the page opens and says so.
- Caddy serves both `edge` and `web`. dependency-cruiser checks React imports. TypeScript stays on 6.0, because
  typescript-eslint does not support 7 yet.

## Consequences

- When the API container is stopped, the proxy answers 502 after its two second limit.
- The entry lets a silent connection to a Python server go after three seconds, before the server closes it at five. Without that, an
  answer could be lost on a connection that was closing: seen on GitHub on 2027-01-02, then here one time in 480.
- A declared range can collide with a VPN or an office network. The setting exists for that.
- Rollback: remove `edge`, `web`, the networks and `apps/web/`.

## Revisit when

`gateway` needs an outgoing network (T11), or the application is served beyond this computer (HTTPS).
