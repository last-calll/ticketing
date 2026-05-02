from sqlalchemy import Column, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
from src.database import Base


class TicketHistory(Base):
    __tablename__ = "ticket_history"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    event_type_id = Column(Integer, ForeignKey("history_event_types.id"))

    event_payload = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow
    )

    ticket = relationship("Ticket", back_populates="history")
    staff = relationship("Staff")
    event_type = relationship("HistoryEventType")
