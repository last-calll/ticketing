from pydantic import BaseModel, EmailStr, ConfigDict
from src.models.types import StaffRole
from typing import Optional


class UserBase(BaseModel):
    email: EmailStr
    role: StaffRole = StaffRole.OPERATOR


class UserCreate(UserBase):
    password: str


class User(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True


class DriverCreate(BaseModel):
    telegram_chat_id: str
    full_name: str
    phone_number: Optional[str] = None


class StaffRead(BaseModel):
    id: int
    role: str
    full_name: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)
