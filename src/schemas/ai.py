from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class AiSessionUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)


class AiSessionCreate(BaseModel):
    context_type: Optional[str] = Field(
        default="general", pattern="^(portfolio|instrument|general)$"
    )
    context_id: Optional[int] = None
    title: Optional[str] = None


class AiSessionResponse(BaseModel):
    id: int
    employee_id: int
    title: Optional[str] = None
    context_type: Optional[str] = None
    context_id: Optional[int] = None
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True}


class AiMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)


class AiMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    tokens_used: Optional[int] = None
    created_date: datetime

    model_config = {"from_attributes": True}


class AiConfigBase(BaseModel):
    provider: str = Field(..., pattern="^(openai|anthropic|ollama)$")
    model: str = Field(..., min_length=1)
    api_key: Optional[str] = None  # plaintext — will be encrypted before storage
    api_base_url: Optional[str] = None
    system_prompt: str = ""
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, ge=100, le=32000)
    is_active: bool = True


class AiConfigUpdate(BaseModel):
    provider: Optional[str] = Field(default=None, pattern="^(openai|anthropic|ollama)$")
    model: Optional[str] = None
    api_key: Optional[str] = None
    api_base_url: Optional[str] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, ge=100, le=32000)
    is_active: Optional[bool] = None


class AiConfigResponse(AiConfigBase):
    id: int
    api_key: Optional[str] = None  # Never returned
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True}


class QuickAnalyzeRequest(BaseModel):
    uid: Optional[str] = None
    portfolio_id: Optional[int] = None
    include_web_search: bool = False


class QuickAnalyzeResponse(BaseModel):
    content: str
    tokens_used: Optional[int] = None
