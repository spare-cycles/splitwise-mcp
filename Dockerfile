# splitwise-mcp image. Built/pushed by CI to ghcr.io/ephasme/splitwise-mcp:<tag> and pinned by the
# mcp-servers compose. Serves the full Splitwise API v3.0 over Streamable HTTP at /mcp (the
# SPLITWISE_MCP_TRANSPORT/FASTMCP_* env below switch the stdio default to HTTP). Stateless —
# no creds bind mount; the only secret is SPLITWISE_API_KEY, supplied at runtime.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    TZ=Europe/Paris \
    SPLITWISE_MCP_TRANSPORT=streamable-http \
    FASTMCP_HOST=0.0.0.0 \
    FASTMCP_PORT=8910

# 1. Dependency layer (cached unless the lock/manifest change).
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# 2. Project source.
COPY src ./src
COPY README.md ./
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:${PATH}"

# Non-root runtime.
RUN useradd -m -u 1000 app && chown -R app /app
USER app

EXPOSE 8910
CMD ["splitwise-mcp"]
