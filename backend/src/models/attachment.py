from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class Attachment(Base):
    __tablename__ = "attachments"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("ticketing.tickets.id"))
    uploaded_by_staff_id = Column(
        Integer, ForeignKey("ticketing.staff.id"), nullable=True
    )
    uploaded_by_driver_id = Column(
        Integer, ForeignKey("ticketing.drivers.id"), nullable=True
    )

    s3_object_key = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    ticket = relationship("Ticket", back_populates="attachments")
    staff = relationship("Staff")
    driver = relationship("Driver")
