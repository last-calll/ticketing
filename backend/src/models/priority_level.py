from sqlalchemy import Column, Integer, String
from src.database import Base


class PriorityLevel(Base):
    __tablename__ = "priority_levels"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True, nullable=False)  # e.g. LOW, MEDIUM, HIGH, URGENT
    label = Column(String, nullable=False)  # e.g. Low, Medium, High, Urgent
    sort_order = Column(Integer, default=0, nullable=False, unique=True)
