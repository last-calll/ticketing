from sqlalchemy import Column, Integer, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
from src.database import Base


class TicketHistory(Base):
    __tablename__ = "ticket_history"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("ticketing.tickets.id"))
    staff_id = Column(Integer, ForeignKey("ticketing.staff.id"), nullable=True)
    event_type_id = Column(Integer, ForeignKey("ticketing.history_event_types.id"))

    event_payload = Column(JSONB, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    ticket = relationship("Ticket", back_populates="history")
    staff = relationship("Staff")
    event_type = relationship("HistoryEventType")
