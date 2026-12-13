# Build context is the repo root (see docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY engine/ /app/engine/
COPY policies/ /app/policies/

# Postgres + Redis drivers and the production uvicorn extras for the container.
RUN pip install "./engine[postgres,redis,serve]"

ENV ATR_HOST=0.0.0.0 \
    ATR_PORT=8000 \
    ATR_POLICY_FILE=/app/policies/default.yaml

EXPOSE 8000

CMD ["atr-engine"]
