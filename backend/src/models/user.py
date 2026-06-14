from sqlalchemy import Column, Integer, String, Enum, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base
from src.models.types import StaffRole


class Staff(Base):
    __tablename__ = "staff"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    role = Column(
        Enum(
            StaffRole, name="staff_role_enum", schema="ticketing", inherit_schema=True
        ),
        nullable=False,
    )
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    pii = relationship("StaffPII", back_populates="staff", uselist=False)

    @property
    def full_name(self):
        return self.pii.full_name if self.pii else None


class StaffPII(Base):
    __tablename__ = "staff_pii"
    __table_args__ = {"schema": "vault"}

    staff_id = Column(Integer, ForeignKey("ticketing.staff.id"), primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    staff = relationship("Staff", back_populates="pii")


class Driver(Base):
    __tablename__ = "drivers"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    telegram_chat_id = Column(String(50), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    pii = relationship("DriverPII", back_populates="driver", uselist=False)

    @property
    def full_name(self):
        return self.pii.full_name if self.pii else None

    @property
    def phone_number(self):
        return self.pii.phone_number if self.pii else None


class DriverPII(Base):
    __tablename__ = "drivers_pii"
    __table_args__ = {"schema": "vault"}

    driver_id = Column(Integer, ForeignKey("ticketing.drivers.id"), primary_key=True)
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    driver = relationship("Driver", back_populates="pii")
