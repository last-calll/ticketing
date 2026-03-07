from sqlalchemy import Column, Integer, String, Enum, Boolean
from sqlalchemy.orm import relationship
from src.database import Base
from src.models.types import UserRole

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.DRIVER)
    is_active = Column(Boolean, default=True)

    # Relationships
    # These let us do: user.created_tickets or user.assigned_tasks
    created_tickets = relationship(
        "Ticket",
        back_populates="creator",
        foreign_keys="[Ticket.creator_id]"
    )
    assigned_tasks = relationship(
        "Ticket",
        back_populates="assignee",
        foreign_keys="[Ticket.assignee_id]"
    )