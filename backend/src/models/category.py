from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship
from src.database import Base
from src.models.types import Priority


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)  # e.g., "Technical", "Customs"
    description = Column(String, nullable=True)

    # The default priority helps suggest urgency to the operator
    default_priority = Column(Enum(Priority), default=Priority.MEDIUM)

    # Link back to tickets
    tickets = relationship("Ticket", back_populates="category")