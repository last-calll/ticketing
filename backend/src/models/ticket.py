from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base
from src.models.types import TicketStatus, ResolutionType


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)

    # Vehicle identification (String to allow for plates like 'ABC-1234')
    vehicle_id = Column(String, index=True, nullable=False)

    # Status and Priority with Indexing for dashboard performance
    status = Column(Enum(TicketStatus), default=TicketStatus.OPEN, index=True)
    priority = Column(String, default="MEDIUM", index=True)

    # Relationships to Category and Users
    category_id = Column(Integer, ForeignKey("categories.id"))
    creator_id = Column(Integer, ForeignKey("users.id"))
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Analysis & Resolution Fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True, index=True)

    resolution_type = Column(Enum(ResolutionType), nullable=True)
    resolution_notes = Column(Text, nullable=True)

    # ORM Mappings
    category = relationship("Category", back_populates="tickets")
    creator = relationship("User", foreign_keys=[creator_id], back_populates="created_tickets")
    assignee = relationship("User", foreign_keys=[assignee_id], back_populates="assigned_tasks")

    # Link to History and Attachments (we will create these models next)
    history = relationship("TicketHistory", back_populates="ticket", cascade="all, delete-orphan")
    attachments = relationship("Attachment", back_populates="ticket", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="ticket", cascade="all, delete-orphan")