from pydantic import BaseModel
from typing import Optional

class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    default_priority: str = "MEDIUM"

class Category(CategoryBase):
    id: int

    class Config:
        from_attributes = True