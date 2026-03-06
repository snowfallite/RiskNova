from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class PlatformSettingsResponse(OrmBase):
    tinvest_use_sandbox: bool = True
    tinvest_token_set: bool = False


class PlatformSettingsUpdate(BaseModel):
    tinvest_use_sandbox: bool | None = None
    tinvest_token: str | None = None


class AISettingsResponse(OrmBase):
    ai_provider: str = "openai"
    ai_model: str = "gpt-4o"
    ai_api_key_set: bool = False
    ai_base_url: str = ""
    ai_system_prompt: str = ""
    ai_temperature: float = 0.7
    ai_max_tokens: int = 2048
    ai_context_messages: int = 20
    tavily_api_key_set: bool = False
    web_search_enabled: bool = True
    web_search_max_results: int = 5


class AISettingsUpdate(BaseModel):
    ai_provider: str | None = None
    ai_model: str | None = None
    ai_api_key: str | None = None
    ai_base_url: str | None = None
    ai_system_prompt: str | None = None
    ai_temperature: float | None = None
    ai_max_tokens: int | None = None
    ai_context_messages: int | None = None
    tavily_api_key: str | None = None
    web_search_enabled: bool | None = None
    web_search_max_results: int | None = None


class TInvestTestResponse(BaseModel):
    success: bool
    message: str
    accounts: list[dict] | None = None


class AITestRequest(BaseModel):
    message: str = "Привет, расскажи о себе"


class AITestResponse(BaseModel):
    success: bool
    message: str
    response: str | None = None
