from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict
from datetime import datetime


# --- Child Schemas ---
class CommentSchema(BaseModel):
    id: int
    ticket_id: int
    staff_id: int
    body: str
    created_at: datetime
    updated_at: Optional[datetime]
    model_config = ConfigDict(from_attributes=True)


class HistorySchema(BaseModel):
    id: int
    ticket_id: int
    staff_id: Optional[int]
    event_type_id: int
    event_payload: Optional[dict]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AttachmentSchema(BaseModel):
    id: int
    ticket_id: int
    s3_object_key: str
    file_name: str
    file_type: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# --- Input Schema (Crucial for Create) ---
class TicketCreate(BaseModel):
    vehicle_id: int
    driver_id: int
    ticket_category_id: int
    priority_level_id: int
    status_id: int
    original_message_lang_id: int
    original_message: str


class TicketStatusUpdate(BaseModel):
    status_id: Optional[int] = None
    new_status: Optional[str] = None
    staff_id: Optional[int] = None
    changed_by_id: Optional[int] = None


# --- Output Schema ---
class Ticket(BaseModel):
    id: int
    vehicle_id: int
    driver_id: int
    operator_id: Optional[int]
    assignee_id: Optional[int]
    ticket_category_id: int
    priority_level_id: int
    status_id: int
    resolution_type_id: Optional[int]
    original_message: str
    description_translated: Optional[str]
    ai_suggestion: Optional[str]
    resolution_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TicketCategory(BaseModel):
    id: int
    name: str
    description: Optional[str]
    model_config = ConfigDict(from_attributes=True)


class PriorityLevel(BaseModel):
    id: int
    code: str
    label: str
    sort_order: int
    model_config = ConfigDict(from_attributes=True)


class AnalyticsSummary(BaseModel):
    categories: Dict[str, int]
    categories_monthly: Dict[str, int]
    statuses: Dict[str, int]
    monthly_solved: Dict[str, int]
