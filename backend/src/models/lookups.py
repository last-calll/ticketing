from sqlalchemy import Column, ForeignKey, Integer, String, DateTime, CHAR, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base
from pgvector.sqlalchemy import VECTOR


class TicketStatus(Base):
    __tablename__ = "ticket_statuses"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class ResolutionType(Base):
    __tablename__ = "resolution_types"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class HistoryEventType(Base):
    __tablename__ = "history_event_types"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Language(Base):
    __tablename__ = "languages"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    code = Column(CHAR(3), unique=True, nullable=False)
    name = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = {"schema": "ticketing"}

    id = Column(Integer, primary_key=True)
    license_plate = Column(String(20), unique=True, nullable=False)
    make_model = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class DocumentCategory(Base):
    __tablename__ = "document_categories"
    __table_args__ = {"schema": "ai"}

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RAGDocument(Base):
    __tablename__ = "rag_documents"
    __table_args__ = {"schema": "ai"}

    id = Column(Integer, primary_key=True)
    s3_object_key = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    uploaded_by_staff_id = Column(
        Integer, ForeignKey("ticketing.staff.id"), nullable=True
    )
    document_category_id = Column(
        Integer, ForeignKey("ai.document_categories.id"), nullable=True
    )
    document_embedding = Column(VECTOR)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    uploaded_by = relationship("Staff")
    document_category = relationship("DocumentCategory")
