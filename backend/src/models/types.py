import enum


class StaffRole(str, enum.Enum):
    OPERATOR = "OPERATOR"
    MANAGER = "MANAGER"
