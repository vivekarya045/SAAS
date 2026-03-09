# ── API Gateway Layer ─────────────────────────────────────────────
# Multi-stage build: slim Python with security tools stripped out
# Only handles routing, validation, auth — no scanning logic

FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

ENV FLASK_APP=app.main
ENV PYTHONUNBUFFERED=1

EXPOSE 4000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:4000/health || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:4000", "--workers", "4", "--timeout", "600", "--keep-alive", "5", "app.main:app"]
