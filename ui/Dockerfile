FROM oven/bun:1.4.2@sha256:9114c058aeae42162ee16dd5084b95fe9473970bb6bcb5b232ab1630f0546895 AS build

ENV NEXT_TELEMETRY_DISABLED=1

WORKDIR /app

COPY package.json bun.lock ./
COPY vendor ./vendor
RUN bun install --frozen-lockfile

COPY . .

ARG KALAM_API_URL=http://api:3551
ARG KALAM_MCP_URL=http://mcp:3553
ENV KALAM_API_URL=$KALAM_API_URL KALAM_MCP_URL=$KALAM_MCP_URL
RUN bun run build

RUN bunx --bun generate-license-file --input package.json --output npm.txt --ci \
    && cat notices.txt npm.txt > THIRD_PARTY_NOTICES \
    && mkdir -p licenses/sabbura-teleprompter \
    && cp node_modules/sabbura-teleprompter/LICENSE node_modules/sabbura-teleprompter/NOTICE licenses/sabbura-teleprompter/ \
    && cp node_modules/@fontsource/atkinson-hyperlegible/LICENSE licenses/OFL-1.1.txt

FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202

ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3550

WORKDIR /app

COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/LICENSE /app/THIRD_PARTY_NOTICES ./
COPY --from=build --chown=node:node /app/licenses ./licenses

USER node

EXPOSE 3550
CMD ["node", "server.js"]
