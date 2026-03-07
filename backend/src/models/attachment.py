from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))

    file_url = Column(String, nullable=False)  # e.g., "uploads/tire_photo_1.jpg"
    file_name = Column(String, nullable=False)  # e.g., "tire_photo_1.jpg"
    file_type = Column(String)  # e.g., "image/jpeg"
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="attachments")