from .ticket import (
    Ticket,
    TicketCreate,
    TicketStatusUpdate,
    TicketUpdate,
    TicketResolve,
    CommentSchema,
    CommentCreate,
    CommentUpdate,
    HistorySchema,
    AttachmentSchema,
    DriverNested,
    VehicleNested,
    AISuggestionRequest,
    AISuggestionResponse,
)
from .user import DriverCreate, StaffRead
from .category import Category
from .priority_level import PriorityLevel
from .analytics import AnalyticsSummary
from .rag import RAGUploadResponse, RAGDocumentResponse

TicketCategory = Category

__all__ = [
    "Ticket",
    "TicketCreate",
    "TicketUpdate",
    "TicketResolve",
    "TicketStatusUpdate",
    "CommentSchema",
    "CommentCreate",
    "CommentUpdate",
    "HistorySchema",
    "AttachmentSchema",
    "DriverCreate",
    "DriverNested",
    "VehicleNested",
    "StaffRead",
    "Category",
    "TicketCategory",
    "PriorityLevel",
    "AnalyticsSummary",
    "RAGUploadResponse",
    "RAGDocumentResponse",
    "AISuggestionRequest",
    "AISuggestionResponse",
]
