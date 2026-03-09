FROM python:3.12-slim

# System deps for tool wrappers (nmap etc. needed for nmap module)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git wget dnsutils nmap \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD celery -A tasks inspect ping || exit 1

# Default: Celery worker — override CMD in compose for beat
CMD ["celery", "-A", "tasks", "worker", "--loglevel=info", "--concurrency=4"]
