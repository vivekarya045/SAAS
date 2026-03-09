#!/bin/sh
# ── Scanning Engine Entrypoint ──────────────────────────────────────
# 1. Updates nuclei templates (persisted via Docker volume)
# 2. Runs tool tracker (writes /app/tool_status.json)
# 3. Launches gunicorn

set -e

NUCLEI_PATH="/app/tools/nuclei"

# ── Step 1: Update nuclei templates ────────────────────────────────
if [ -x "$NUCLEI_PATH" ]; then
    echo "📦 Updating nuclei templates..."
    "$NUCLEI_PATH" -update-templates 2>&1 || \
        echo "⚠️  Nuclei template update failed (will use cached templates)"
    echo "✅ Nuclei templates ready"
else
    echo "⚠️  Nuclei binary not found at $NUCLEI_PATH — skipping template update"
fi

# ── Step 2: Run tool tracker ───────────────────────────────────────
python3 /app/tool_tracker.py || echo "⚠️  Tool tracker failed (non-blocking)"

# ── Step 3: Launch gunicorn ────────────────────────────────────────
exec gunicorn --bind 0.0.0.0:8888 --workers 4 --threads 8 \
     --timeout 300 --graceful-timeout 60 app.hexstrike_server:app
