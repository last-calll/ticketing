from .ticket import (
    Ticket,
    TicketCreate,
    TicketStatusUpdate,
    CommentSchema,
    HistorySchema,
    AttachmentSchema
)
from .user import User, UserCreate
from .category import Category
from .priority_level import PriorityLevel
from .analytics import AnalyticsSummary

TicketCategory = Category

__all__ = [
    "Ticket",
    "TicketCreate",
    "TicketStatusUpdate",
    "CommentSchema",
    "HistorySchema",
    "AttachmentSchema",
    "User",
    "UserCreate",
    "Category",
    "TicketCategory",
    "PriorityLevel",
    "AnalyticsSummary"
]
