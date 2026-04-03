from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SettingUpdate(BaseModel):
    value: str
    description: Optional[str] = None


class SettingResponse(BaseModel):
    id: int
    setting_key: str
    setting_value: str
    description: Optional[str] = None
    updated_date: datetime

    model_config = {"from_attributes": True}
