FROM python:3.13-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src/ src/
RUN uv sync --locked --no-dev --no-editable

FROM python:3.13-slim
RUN useradd --create-home --uid 10001 --user-group fincrime
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    HOME="/home/fincrime" \
    PYTHONDONTWRITEBYTECODE=1
USER fincrime
RUN mkdir -p /home/fincrime/.cache/fincrime-mcp
ENTRYPOINT ["fincrime-mcp"]
