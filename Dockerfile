# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim AS builder

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock README.md ./
COPY packages/shared_kernel ./packages/shared_kernel
COPY svc_identidad/pyproject.toml ./svc_identidad/pyproject.toml
COPY svc_infraestructura/pyproject.toml ./svc_infraestructura/pyproject.toml
COPY svc_catalogo/pyproject.toml ./svc_catalogo/pyproject.toml
COPY svc_terceros/pyproject.toml ./svc_terceros/pyproject.toml
COPY svc_transporte/pyproject.toml ./svc_transporte/pyproject.toml
COPY svc_inventarios/pyproject.toml ./svc_inventarios/pyproject.toml
COPY svc_compras/pyproject.toml ./svc_compras/pyproject.toml
COPY svc_ventas/pyproject.toml ./svc_ventas/pyproject.toml
COPY svc_reportes/pyproject.toml ./svc_reportes/pyproject.toml

RUN uv sync --frozen --no-dev --no-install-workspace

ARG SERVICE_NAME
RUN test -n "$SERVICE_NAME" || (echo "ERROR: debe especificar --build-arg SERVICE_NAME=svc_..." && exit 1)

COPY ${SERVICE_NAME} /app/${SERVICE_NAME}


FROM python:3.11-slim-bookworm AS runtime

ARG SERVICE_NAME
WORKDIR /app

ENV SERVICE_NAME=${SERVICE_NAME} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/packages/shared_kernel/src \
    PATH="/app/.venv/bin:$PATH" \
    PORT=8000

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/packages/shared_kernel/src /app/packages/shared_kernel/src
COPY --from=builder /app/${SERVICE_NAME} /app/${SERVICE_NAME}

CMD ["sh", "-c", "exec gunicorn ${SERVICE_NAME}.config.wsgi:application --bind 0.0.0.0:${PORT} --workers ${GUNICORN_WORKERS:-2} --timeout 60 --access-logfile - --error-logfile -"]
