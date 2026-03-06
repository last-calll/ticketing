from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from ..database import Base  # Look one folder up for Base

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    driver_name = Column(String)
    vehicle_id = Column(String)
    issue = Column(String)
    status = Column(String, default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)