FROM python:3.12-slim

LABEL maintainer="Cystar Security" \
      description="HexStrike Intelligence - AI Risk Analysis Service"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8889

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:8889/health || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8889", "--workers", "2", "--threads", "4", \
     "--timeout", "300", "--keep-alive", "5", "app.intelligence_server:app"]
