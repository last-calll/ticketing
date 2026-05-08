from pydantic import BaseModel, ConfigDict
from typing import Optional


class DriverCreate(BaseModel):
    telegram_chat_id: str
    full_name: str
    phone_number: Optional[str] = None


class StaffRead(BaseModel):
    id: int
    role: str
    full_name: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)
