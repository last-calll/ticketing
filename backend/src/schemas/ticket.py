from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict
from datetime import datetime
from .category import Category as TicketCategory
from .priority_level import PriorityLevel
from .user import StaffRead


# --- Child Schemas ---
class CommentSchema(BaseModel):
    id: int
    ticket_id: int
    staff_id: int
    body: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class CommentCreate(BaseModel):
    body: str
    staff_id: int


class CommentUpdate(BaseModel):
    body: str


class HistoryEventTypeNested(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class HistorySchema(BaseModel):
    id: int
    ticket_id: int
    event_type_id: int
    created_at: datetime
    staff_id: Optional[int] = None
    staff: Optional[StaffRead] = None
    event_type: Optional[HistoryEventTypeNested] = None
    event_payload: Optional[dict] = None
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
    title: str
    description: str
    original_message: str
    # Reverted back: holds the AI RAG instructions during automated system creation
    ai_suggestion: Optional[str] = None  

class AISuggestionRequest(BaseModel):
    title: str
    description: str
    ticket_category_id: int
    priority_level_id: int

class AISuggestionResponse(BaseModel):
    ai_suggestion: str


class TicketStatusUpdate(BaseModel):
    status: str
    staff_id: int


class TicketUpdate(BaseModel):
    staff_id: int
    title: Optional[str] = None
    description: Optional[str] = None
    status_id: Optional[int] = None
    operator_id: Optional[int] = None
    ticket_category_id: Optional[int] = None
    priority_level_id: Optional[int] = None
    resolution_type_id: Optional[int] = None
    ai_suggestion: Optional[str] = None  # Receives manual supervisor tweaks smoothly
    resolution_notes: Optional[str] = None




class TicketResolve(BaseModel):
    resolution_type_id: int
    resolution_notes: str
    staff_id: int


# --- Output Nested Schemas ---
class VehicleNested(BaseModel):
    id: int
    license_plate: str
    make_model: str
    model_config = ConfigDict(from_attributes=True)


class DriverNested(BaseModel):
    id: int
    telegram_chat_id: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class ResolutionTypeNested(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class LanguageNested(BaseModel):
    id: int
    code: str
    name: str
    model_config = ConfigDict(from_attributes=True)


class TicketStatus(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# --- Output Schema ---
class Ticket(BaseModel):
    id: int
    vehicle_id: int
    driver_id: int
    ticket_category_id: int
    priority_level_id: int
    status_id: int
    original_message: str
    created_at: datetime
    updated_at: datetime
    operator_id: Optional[int] = None
    resolution_type_id: Optional[int] = None
    ai_suggestion: Optional[str] = None
    resolution_notes: Optional[str] = None
    source: str
    title: str
    description: str
    priority: Optional[PriorityLevel] = None
    status: Optional[TicketStatus] = None
    category: Optional[TicketCategory] = None
    original_message_lang: Optional[LanguageNested] = None
    vehicle: Optional[VehicleNested] = None
    driver: Optional[DriverNested] = None
    operator: Optional[StaffRead] = None
    resolution_type: Optional[ResolutionTypeNested] = None
    comments: Optional[List[CommentSchema]] = []
    attachments: Optional[List[AttachmentSchema]] = []
    model_config = ConfigDict(from_attributes=True)