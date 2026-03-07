from pydantic import BaseModel
from typing import Optional
from src.models.types import Priority

class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    default_priority: Priority = Priority.MEDIUM

class Category(CategoryBase):
    id: int

    class Config:
        from_attributes = True