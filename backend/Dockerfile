# Container image for the FastAPI backend (all three agents, MCP tools, A2A).
FROM python:3.12-slim

# LITELLM_LOCAL_MODEL_COST_MAP: use LiteLLM's bundled price list instead of downloading it
# at startup. It also saves about 40 MB of RAM, which matters on a 512 MB free server.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    LITELLM_LOCAL_MODEL_COST_MAP=True

WORKDIR /app

RUN pip install --no-cache-dir uv

# 1) Dependencies first: this layer is cached until pyproject.toml or uv.lock changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# 2) Then the code, which changes often.
COPY app ./app

# Don't run as root inside the container.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH" \
    PORT=8000
EXPOSE 8000

# Hosting platforms tell the app which port to use through $PORT.
CMD ["sh", "-c", "uvicorn app.api.main:app --host 0.0.0.0 --port ${PORT}"]
