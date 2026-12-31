# Built from the repository root, because the lockfile covers the whole workspace.
FROM node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS dependencies
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0 CI=true
WORKDIR /repo
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
RUN corepack enable && pnpm install --frozen-lockfile

FROM dependencies AS source
COPY apps/web apps/web
WORKDIR /repo/apps/web

FROM source AS checks
ENV HOME=/tmp
USER node
CMD ["npm", "run", "--silent", "check"]

FROM source AS build
RUN npm run build

FROM dependencies AS renderer-dependencies
RUN pnpm install --frozen-lockfile --prod

# Chromium. The version of the image and the ones of playwright and @playwright/test move together.
FROM mcr.microsoft.com/playwright:v1.66.1-noble@sha256:6e51ecafc37cbc4a35e851b5610767561f89e7f0de7d2e91032b74a24f854199 AS browser
ENV HOME=/tmp
WORKDIR /repo/apps/web
USER pwuser

# Browser tests.
FROM browser AS e2e
COPY --from=build /repo /repo
ENTRYPOINT ["npx", "playwright", "test"]

# Prints the built page into a PDF. Node removes the types when it reads the files.
FROM browser AS renderer
COPY --from=renderer-dependencies /repo /repo
COPY --from=build /repo/apps/web/dist dist
COPY apps/web/renderer renderer
CMD ["node", "renderer/main.ts"]

FROM caddy:2.11.9-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0 AS runtime
# Without this, the binary cannot start once every Linux capability is dropped.
RUN setcap -r /usr/bin/caddy
COPY apps/web/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /repo/apps/web/dist /srv
USER 1000:1000
