from pydantic import BaseModel, EmailStr
from src.models.types import UserRole

class UserBase(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.DRIVER

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True