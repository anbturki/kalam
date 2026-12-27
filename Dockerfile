FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim@sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY README.md LICENSE ./
COPY notices/api.txt ./THIRD_PARTY_NOTICES
COPY src ./src
RUN uv sync --frozen --no-dev \
    && useradd --uid 1000 --create-home kalam \
    && install -d -o kalam -g kalam data

RUN UV_CACHE_DIR=/tmp/uv uvx pip-licenses@6.0.2 --python .venv/bin/python --from=mixed --format=plain-vertical --with-urls \
        --with-license-files --without-license-paths --with-notice-files --without-notice-paths > /tmp/python.txt \
    && sed '/^UNKNOWN$/d' /tmp/python.txt >> THIRD_PARTY_NOTICES \
    && rm -rf /tmp/uv /tmp/python.txt

ENV PATH="/app/.venv/bin:$PATH"

USER kalam

EXPOSE 3551
CMD ["kalam", "api", "--host", "0.0.0.0"]
