from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, AliasChoices, SecretStr
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "RiskNova"
    debug: bool = False
    secret_key: str = Field(default="risknova-secret-key-change-in-production-123456")

    # Database (MSSQL)
    db_host: str = "localhost"
    db_port: int = 1433
    db_name: str = "risknova"
    db_user: str = "sa"
    db_password: str = "RiskNova_Pass123"
    db_driver: str = "ODBC Driver 18 for SQL Server"

    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_password: Optional[str] = None

    # Tinkoff API
    tinkoff_api_token: str = ""

    # JWT
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30

    # Encryption key for API secrets (Fernet) — base64 url-safe 32 bytes
    encryption_key: str = ""

    # Tavily web search (accepts both TAVILY_API_KEY and TAVILY_API_TOKEN)
    tavily_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("tavily_api_key", "tavily_api_token"),
    )

    # Cache TTLs (seconds)
    cache_ttl_fundamentals: int = 300
    cache_ttl_price: int = 300
    cache_ttl_search: int = 1800
    cache_ttl_analytics: int = 600
    cache_ttl_ai_session: int = 3600

    @property
    def database_url(self) -> str:
        driver = self.db_driver.replace(" ", "+")
        return (
            f"mssql+aioodbc://{self.db_user}:{self.db_password}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}"
            f"?driver={driver}&TrustServerCertificate=yes&Encrypt=no"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
