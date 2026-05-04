from pydantic import BaseModel, EmailStr
from src.models.types import StaffRole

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