# syntax=docker/dockerfile:1

FROM node:22-slim AS web-builder
WORKDIR /build/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim AS runtime
ARG VERSION=0.1.0
LABEL org.opencontainers.image.title="immich-add-ons" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.licenses="BSD-3-Clause"

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src/ ./src/
COPY --from=web-builder /build/web/dist ./web/dist/

RUN uv sync --frozen --no-dev --no-editable \
    && groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid appuser --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER 10001:10001

ENV PATH="/app/.venv/bin:${PATH}" \
    ADDONS_DB_PATH="/app/data/immich-addons.db" \
    WEB_DIST_DIR="/app/web/dist" \
    APP_HOST="0.0.0.0" \
    APP_PORT="8080"

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8080/api/health || exit 1

ENTRYPOINT ["immich-addons"]
CMD ["serve"]
