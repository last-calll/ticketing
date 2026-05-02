from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class Attachment(Base):
    __tablename__ = "attachments"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    uploaded_by_staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    uploaded_by_driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)

    s3_object_key = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow
    )
    ticket = relationship("Ticket", back_populates="attachments")
    staff = relationship("Staff")
    driver = relationship("Driver")
