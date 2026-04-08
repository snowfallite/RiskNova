FROM python:3.12.12-slim

# ── System dependencies + ODBC Driver 18 for SQL Server ─────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl gnupg2 apt-transport-https ca-certificates \
        unixodbc unixodbc-dev \
        tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng \
        poppler-utils \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
       | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
       > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends \
        msodbcsql18 mssql-tools18 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

ENV PATH="/opt/mssql-tools18/bin:$PATH"
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8

# ── DejaVu fonts for PDF Cyrillic ────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# ── uv ───────────────────────────────────────────────────────────────────────
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /uvx /bin/

# ── Application ──────────────────────────────────────────────────────────────
WORKDIR /app
COPY pyproject.toml ./
RUN UV_KEYRING_PROVIDER=disabled uv sync --no-dev --python 3.12.12

# ── Playwright + Chromium (for e-disclosure.ru JS challenge) ─────────────────
RUN uv run playwright install --with-deps chromium

COPY . .

ENV UV_COMPILE_BYTECODE=1
ENV UV_NO_CACHE=1
ENV PATH="/app/.venv/bin:$PATH"

# ── Entrypoint ───────────────────────────────────────────────────────────────
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

RUN mkdir -p /app/reports

EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
