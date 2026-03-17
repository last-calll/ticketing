from sqlalchemy import Column, Integer, String
from src.database import Base


class PriorityLevel(Base):
    __tablename__ = "priority_levels"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)  # e.g. LOW, MEDIUM, HIGH, URGENT
    label = Column(String, nullable=False)  # e.g. Low, Medium, High, Urgent
    sort_order = Column(Integer, default=0, nullable=False)

