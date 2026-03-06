from datetime import datetime

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class ChatCreate(BaseModel):
    title: str = "Новый чат"


class ChatUpdate(BaseModel):
    title: str


class ChatResponse(OrmBase):
    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str
    page_context: dict | None = None


class MessageResponse(OrmBase):
    id: str
    chat_id: str
    role: str
    content: str
    model: str | None = None
    tokens_used: int | None = None
    created_at: datetime
