from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class TicketHistory(Base):
    __tablename__ = "ticket_history"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    changed_by_id = Column(Integer, ForeignKey("users.id"))

    old_status = Column(String, nullable=True)
    new_status = Column(String, nullable=False)
    event_type = Column(String, default="status_change")  # e.g., "status_change", "reassignment"

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ticket = relationship("Ticket", back_populates="history")
    user = relationship("User")