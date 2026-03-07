import enum

class UserRole(str, enum.Enum):
    DRIVER = "DRIVER"
    OPERATOR = "OPERATOR"
    ADMIN = "ADMIN"

class TicketStatus(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

class Priority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"

class ResolutionType(str, enum.Enum):
    FIXED = "FIXED"
    REPLACED = "REPLACED"
    FALSE_ALARM = "FALSE_ALARM"
    REJECTED = "REJECTED"
    REPAIRED_ON_SITE = "REPAIRED_ON_SITE"