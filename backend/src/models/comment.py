from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("ticketing.tickets.id"))
    staff_id = Column(Integer, ForeignKey("ticketing.staff.id"))
    body = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    ticket = relationship("Ticket", back_populates="comments")
    staff = relationship("Staff")
