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

# --- 3. Migrate VARCHAR -> NVARCHAR for Cyrillic support ---
echo "[3/4] Migrating columns to Unicode (NVARCHAR)..."
/opt/mssql-tools18/bin/sqlcmd \
    -S "${DB_HOST},${DB_PORT}" \
    -U "${DB_USER}" \
    -P "${DB_PASSWORD}" \
    -d "${DB_NAME}" \
    -C -b \
    -Q "
IF EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='portfolios' AND COLUMN_NAME='name' AND DATA_TYPE='varchar')
    ALTER TABLE portfolios ALTER COLUMN name NVARCHAR(255) NOT NULL;
IF EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='portfolios' AND COLUMN_NAME='description' AND DATA_TYPE IN ('text','varchar'))
    ALTER TABLE portfolios ALTER COLUMN description NVARCHAR(MAX) NULL;
IF EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='client_reports' AND COLUMN_NAME='title' AND DATA_TYPE='varchar')
    ALTER TABLE client_reports ALTER COLUMN title NVARCHAR(255) NOT NULL;
"
echo "  Migration complete."

# --- 4. Run seed (creates tables + default data) ---
echo "[4/4] Running seed script..."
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
