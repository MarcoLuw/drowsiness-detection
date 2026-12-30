# One target per service: docker build --target screening .
FROM python:3.13-slim-bookworm AS base
COPY --from=ghcr.io/astral-sh/uv:0.7.21 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
RUN useradd --create-home app && mkdir data logs && chown app data logs
COPY pyproject.toml uv.lock ./
COPY config config
COPY schema schema
COPY loggers loggers
COPY common common

FROM base AS screening
# System libraries needed by MediaPipe and OpenCV
RUN apt-get update \
    && apt-get install -y --no-install-recommends libegl1 libgl1 libgles2 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN uv sync --frozen --no-dev --group screening
COPY scripts scripts
RUN python -m scripts.download_face_model
COPY services/__init__.py services/__init__.py
COPY services/screening services/screening
USER app
CMD ["uvicorn", "--factory", "services.screening.main:create_app", "--host", "0.0.0.0", "--port", "8001"]

FROM base AS supervisor
RUN uv sync --frozen --no-dev --group supervisor
COPY services/__init__.py services/__init__.py
COPY services/supervisor services/supervisor
USER app
CMD ["uvicorn", "--factory", "services.supervisor.main:create_app", "--host", "0.0.0.0", "--port", "8002"]

FROM base AS ui
RUN uv sync --frozen --no-dev --group ui
COPY .streamlit .streamlit
COPY ui ui
USER app
CMD ["python", "-m", "streamlit", "run", "ui/app.py", "--server.address", "0.0.0.0", "--server.port", "8501", "--server.headless", "true"]
