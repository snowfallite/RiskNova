from pydantic import BaseModel, EmailStr

from backend.app.schemas.common import OrmBase


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserMe(OrmBase):
    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    is_active: bool
