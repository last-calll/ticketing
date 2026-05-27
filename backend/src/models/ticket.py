from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    vehicle_id = Column(Integer, ForeignKey("ticketing.vehicles.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("ticketing.drivers.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("ticketing.staff.id"), nullable=True)
    assignee_id = Column(Integer, ForeignKey("ticketing.staff.id"), nullable=True)
    ticket_category_id = Column(
        Integer, ForeignKey("ticketing.ticket_categories.id"), nullable=False
    )
    priority_level_id = Column(
        Integer, ForeignKey("ticketing.priority_levels.id"), nullable=False
    )
    status_id = Column(
        Integer, ForeignKey("ticketing.ticket_statuses.id"), nullable=False
    )
    resolution_type_id = Column(
        Integer, ForeignKey("ticketing.resolution_types.id"), nullable=True
    )
    original_message_lang_id = Column(
        Integer, ForeignKey("ticketing.languages.id"), nullable=False
    )

    original_message = Column(Text, nullable=False)
    description_translated = Column(Text, nullable=True)
    
    # Kept intact: Houses all RAG SOP instructions 
    ai_suggestion = Column(Text, nullable=True)
    
    resolution_notes = Column(Text, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    # ORM Mappings
    vehicle = relationship("Vehicle")
    driver = relationship("Driver")
    operator = relationship("Staff", foreign_keys=[operator_id])
    assignee = relationship("Staff", foreign_keys=[assignee_id])
    ticket_category = relationship("TicketCategory", back_populates="tickets")
    priority_level = relationship("PriorityLevel")
    status = relationship("TicketStatus")
    resolution_type = relationship("ResolutionType")
    original_message_lang = relationship("Language")

    history = relationship(
        "TicketHistory", back_populates="ticket", cascade="all, delete-orphan"
    )
    attachments = relationship(
        "Attachment", back_populates="ticket", cascade="all, delete-orphan"
    )
    comments = relationship(
        "Comment", back_populates="ticket", cascade="all, delete-orphan"
    )