from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from src.database import Base


class TicketCategory(Base):
    __tablename__ = "ticket_categories"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)  # e.g., "Technical", "Customs"
    description = Column(String, nullable=True)

    # Link back to tickets
    tickets = relationship("Ticket", back_populates="ticket_category")
