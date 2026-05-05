from .ticket import (
    Ticket,
    TicketCreate,
    TicketStatusUpdate,
    TicketUpdate,
    TicketResolve,
    TicketAssignment,
    CommentSchema,
    CommentCreate,
    CommentUpdate,
    HistorySchema,
    AttachmentSchema,
)
from .user import User, UserCreate, DriverCreate
from .category import Category
from .priority_level import PriorityLevel
from .analytics import AnalyticsSummary

TicketCategory = Category

__all__ = [
    "Ticket",
    "TicketCreate",
    "TicketUpdate",
    "TicketAssignment",
    "TicketResolve",
    "TicketStatusUpdate",
    "CommentSchema",
    "CommentCreate",
    "CommentUpdate",
    "HistorySchema",
    "AttachmentSchema",
    "User",
    "UserCreate",
    "DriverCreate",
    "Category",
    "TicketCategory",
    "PriorityLevel",
    "AnalyticsSummary",
]
