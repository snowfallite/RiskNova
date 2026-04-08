import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


class _NoHealthFilter(logging.Filter):
    """Suppress uvicorn access log entries for the /health endpoint."""
    def filter(self, record: logging.LogRecord) -> bool:
        return "GET /health" not in record.getMessage()


logging.getLogger("uvicorn.access").addFilter(_NoHealthFilter())

from t_tech.invest import AsyncClient
from dotenv import load_dotenv

load_dotenv()

from src.core.config import settings
from src.core.redis_client import close_redis
from src.core.database import dispose_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup/shutdown: open shared gRPC channel and Redis pool."""
    token = settings.tinkoff_api_token or os.getenv("TINKOFF_API_TOKEN", "")

    # Shared invest client (kept open for legacy routes)
    async with AsyncClient(token or "dummy_token") as invest_client:
        app.state.invest_client = invest_client

        # Create DB tables if they don't exist
        try:
            from src.core.database import create_all_tables
            await create_all_tables()
        except Exception as exc:
            print(f"[WARNING] DB table creation failed: {exc}")

        yield

    # Cleanup Redis pool and DB connection pool
    await close_redis()
    await dispose_engine()


app = FastAPI(
    title="RiskNova Analytical Platform",
    version="2.0.0",
    description="Investment portfolio analytics platform with AI assistant",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Import all models so Base.metadata is fully populated before create_all_tables ---
import src.models  # noqa: F401, E402

# --- V1 API routes (registered FIRST — take precedence over legacy on same paths) ---
from src.api.v1.auth import router as auth_router
from src.api.v1.admin.users import router as admin_users_router
from src.api.v1.admin.clients import router as admin_clients_router
from src.api.v1.admin.ai_config import router as admin_ai_router
from src.api.v1.admin.settings import router as admin_settings_router
from src.api.v1.analyst.clients import router as clients_router
from src.api.v1.analyst.portfolios import router as portfolios_router
from src.api.v1.analyst.instruments import router as instruments_v1_router
from src.api.v1.analyst.issuers import router as issuers_router
from src.api.v1.analyst.ai import router as ai_router
from src.api.v1.analyst.disclosure import router as disclosure_router
from src.api.v1.analyst.dashboard import router as dashboard_router
from src.api.v1.analyst.reports import router as reports_router

API_PREFIX = "/api/v1"

app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(admin_users_router, prefix=API_PREFIX)
app.include_router(admin_clients_router, prefix=API_PREFIX)
app.include_router(admin_ai_router, prefix=API_PREFIX)
app.include_router(admin_settings_router, prefix=API_PREFIX)
app.include_router(clients_router, prefix=API_PREFIX)
app.include_router(portfolios_router, prefix=API_PREFIX)
app.include_router(instruments_v1_router, prefix=API_PREFIX)
app.include_router(issuers_router, prefix=API_PREFIX)
app.include_router(ai_router, prefix=API_PREFIX)
app.include_router(disclosure_router, prefix=API_PREFIX)
app.include_router(dashboard_router, prefix=API_PREFIX)
app.include_router(reports_router, prefix=API_PREFIX)

# --- Legacy routes ---
from src.api.charts import charts_router
app.include_router(charts_router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "2.0.0"}
