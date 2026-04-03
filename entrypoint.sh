#!/bin/bash
set -e

echo "=== RiskNova entrypoint ==="

# --- 1. Wait for MSSQL ---
echo "[1/3] Waiting for MSSQL at ${DB_HOST}:${DB_PORT}..."
until /opt/mssql-tools18/bin/sqlcmd \
    -S "${DB_HOST},${DB_PORT}" \
    -U "${DB_USER}" \
    -P "${DB_PASSWORD}" \
    -Q "SELECT 1" \
    -C -b -l 2 > /dev/null 2>&1; do
  echo "  MSSQL not ready yet, retrying in 3s..."
  sleep 3
done
echo "  MSSQL is up."

# --- 2. Create database if it doesn't exist ---
echo "[2/3] Ensuring database '${DB_NAME}' exists..."
/opt/mssql-tools18/bin/sqlcmd \
    -S "${DB_HOST},${DB_PORT}" \
    -U "${DB_USER}" \
    -P "${DB_PASSWORD}" \
    -C -b \
    -Q "IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '${DB_NAME}') CREATE DATABASE [${DB_NAME}];"
echo "  Database ready."

# --- 3. Run seed (creates tables + default data) ---
echo "[3/3] Running seed script..."
uv run python scripts/seed.py
echo "  Seed complete."

# --- 4. Start server ---
echo "Starting uvicorn..."
exec uv run uvicorn src.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1 \
    --loop uvloop \
    --http httptools
