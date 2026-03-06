from pydantic import BaseModel
from datetime import datetime

class TicketBase(BaseModel):
    driver_name: str
    vehicle_id: str
    issue: str

class TicketCreate(TicketBase):
    pass # Data coming IN from React

class Ticket(TicketBase):
    id: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True # Tells Pydantic to work with SQLAlchemy