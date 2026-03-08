from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
from src.models.types import TicketStatus, Priority

# --- Child Schemas ---
class CommentSchema(BaseModel):
    id: int
    ticket_id: int
    user_id: int
    body: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class HistorySchema(BaseModel):
    id: int
    old_status: Optional[str]
    new_status: str
    event_type: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttachmentSchema(BaseModel):
    id: int
    file_url: str
    file_name: str
    file_type: str
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Input Schema (Crucial for Create) ---
class TicketCreate(BaseModel):
    title: str
    description: Optional[str] = None
    vehicle_id: str
    category_id: int
    priority: Priority = Priority.MEDIUM
    creator_id: int

class TicketStatusUpdate(BaseModel):
    new_status: TicketStatus
    changed_by_id: int

# --- Output Schema ---
class Ticket(BaseModel):
    id: int
    title: str
    description: Optional[str]
    vehicle_id: str
    status: TicketStatus
    priority: Priority
    category_id: int
    creator_id: int
    created_at: datetime
    updated_at: datetime

    # These use the Child Schemas defined above
    comments: List[CommentSchema] = []
    history: List[HistorySchema] = []
    attachments: List[AttachmentSchema] = []

    model_config = ConfigDict(from_attributes=True)
