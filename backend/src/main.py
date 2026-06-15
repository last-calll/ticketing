import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status, Query, Response, Body, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, text, or_, and_
from typing import List, Optional
import json
from datetime import datetime, timezone, timedelta
import asyncio
import random

from src.database import engine, get_db, SessionLocal
from src.models import (
    Base,
    Ticket,
    TicketCategory as TicketCategoryModel,
    TicketHistory,
    PriorityLevel,
    TicketStatus as TicketStatusModel,
    Driver,
    Staff,
    Vehicle,
    Comment,
    Attachment,
    RAGDocument,
)
from src.models.lookups import Language, ResolutionType, HistoryEventType, DocumentCategory
from src.models.user import StaffPII, DriverPII
from src.schemas import (
    TicketCreate,
    TicketUpdate,
    TicketStatusUpdate,
    TicketResolve,
    Ticket as TicketSchema,
    DriverCreate,
    AnalyticsSummary,
    CommentSchema,
    CommentCreate,
    CommentUpdate,
    HistorySchema,
    DriverNested,
    VehicleNested,
    StaffRead,
    RAGUploadResponse,
    RAGDocumentResponse,
)
from src.telegram_notifier import notify_driver_status_change
from src.schemas import (
    AISuggestionRequest,
    AISuggestionResponse,
)
from src.s3_utils import upload_file_to_s3, get_s3_client, AWS_S3_BUCKET
from dotenv import load_dotenv
from fastapi.responses import StreamingResponse

from src.bot.ingest_docs import build_vector_database
import os

load_dotenv()


# Initialize Schemas and Tables
def _initialize_db():
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS ticketing"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS ai"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS analytics"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS vault"))

    Base.metadata.create_all(bind=engine)


def _ensure_seed_data():
    _initialize_db()
    with SessionLocal() as db:
        if db.query(PriorityLevel).count() == 0:
            # Note: This is a fallback; primary seeding should be via the SQL dump
            db.add_all(
                [
                    PriorityLevel(code="LOW", label="Low", sort_order=10),
                    PriorityLevel(code="MEDIUM", label="Medium", sort_order=20),
                    PriorityLevel(code="HIGH", label="High", sort_order=30),
                    PriorityLevel(code="URGENT", label="Urgent", sort_order=40),
                ]
            )
            db.commit()


_ensure_seed_data()

app = FastAPI(title="Logistics Ticketing")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AUTO_ASSIGN_TIMEOUT_MINUTES = 30

async def auto_assign_tickets():
    while True:
        try:
            await asyncio.sleep(60)
            with SessionLocal() as db:
                timeout_threshold = datetime.now(timezone.utc) - timedelta(minutes=AUTO_ASSIGN_TIMEOUT_MINUTES)
                
                # check uppercase instead
                active_status_names = ['CREATED', 'PENDING INFO', 'IN PROGRESS']
                active_status_ids = [s.id for s in db.query(TicketStatusModel).filter(func.upper(TicketStatusModel.name).in_(active_status_names)).all()]
                
                unclaimed_tickets = db.query(Ticket).filter(
                    Ticket.operator_id.is_(None),
                    Ticket.status_id.in_(active_status_ids),
                    Ticket.created_at < timeout_threshold
                ).all()
                
                if unclaimed_tickets:
                    operators = db.query(Staff).filter(Staff.role == 'OPERATOR').all()
                    if operators:
                        assigned_event_id = get_event_type_id(db, 'ASSIGNED')
                        assigned_ticket_ids = []
                        for ticket in unclaimed_tickets:
                            chosen_op = random.choice(operators)
                            ticket.operator_id = chosen_op.id
                            assigned_ticket_ids.append(ticket.id)
                            
                            history = TicketHistory(
                                ticket_id=ticket.id,
                                staff_id=None,
                                event_type_id=assigned_event_id,
                                event_payload=json.dumps({
                                    "operator_id": chosen_op.id,
                                    "ai_suggestion": f"Auto-assigned to {chosen_op.pii.full_name if chosen_op.pii else 'an operator'} after 15 minutes of inactivity."
                                })
                            )
                            db.add(history)
                        db.commit()
                        for ticket_id in assigned_ticket_ids:
                            asyncio.create_task(notify_driver_status_change(ticket_id))
        except Exception as e:
            print(f"Auto-assign task error: {e}")

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(auto_assign_tickets())

TICKET_LOAD_OPTIONS = (
    joinedload(Ticket.priority_level),
    joinedload(Ticket.status),
    joinedload(Ticket.ticket_category),
    joinedload(Ticket.vehicle),
    joinedload(Ticket.driver).joinedload(Driver.pii),
    joinedload(Ticket.operator).joinedload(Staff.pii),
    joinedload(Ticket.resolution_type),
    joinedload(Ticket.original_message_lang),
    selectinload(Ticket.comments),
    selectinload(Ticket.attachments),
)


def get_event_type_id(db: Session, name: str) -> int:
    """Helper to dynamically fetch event type IDs to avoid hardcoded magic numbers."""
    event = db.query(HistoryEventType).filter(HistoryEventType.name == name).first()
    if not event:
        raise ValueError(f"History event type '{name}' not found.")
    return event.id


def _prepare_ticket_response(ticket: Ticket) -> dict:
    """Helper to inject labels into the Ticket schema from relationships."""
    data = {
        column.name: getattr(ticket, column.name) for column in ticket.__table__.columns
    }

    data["priority"] = ticket.priority_level
    data["status"] = ticket.status
    data["category"] = ticket.ticket_category
    data["vehicle"] = ticket.vehicle
    data["resolution_type"] = ticket.resolution_type
    data["original_message_lang"] = ticket.original_message_lang

    if ticket.driver:
        data["driver"] = DriverNested(
            id=ticket.driver.id,
            telegram_chat_id=ticket.driver.telegram_chat_id,
            full_name=ticket.driver.pii.full_name if ticket.driver.pii else None,
            phone_number=ticket.driver.pii.phone_number if ticket.driver.pii else None,
        )

    if ticket.operator:
        data["operator"] = StaffRead(
            id=ticket.operator.id,
            role=ticket.operator.role.value
            if hasattr(ticket.operator.role, "value")
            else ticket.operator.role,
            full_name=ticket.operator.pii.full_name if ticket.operator.pii else None,
        )


    # We no longer parse title/description manually as they are separate columns

    if hasattr(ticket, "comments"):
        data["comments"] = [
            {
                "id": c.id,
                "ticket_id": c.ticket_id,
                "staff_id": c.staff_id,
                "body": c.body,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
            }
            for c in ticket.comments
            if c.is_active
        ]

    if hasattr(ticket, "attachments"):
        data["attachments"] = [
            {
                "id": a.id,
                "ticket_id": a.ticket_id,
                "s3_object_key": a.s3_object_key,
                "file_name": a.file_name,
                "file_type": a.file_type or "application/octet-stream",
                "created_at": a.created_at,
            }
            for a in ticket.attachments
            if a.is_active
        ]

    return TicketSchema(**data).model_dump()


@app.get("/")
def root():
    return {"status": "online"}


# --- 1. TICKETS ---
@app.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    return db.query(TicketCategoryModel).all()


@app.get("/document-categories")
def list_document_categories(db: Session = Depends(get_db)):
    """List all document categories for PDFs."""
    return db.query(DocumentCategory).all()


@app.get("/priorities")
def list_priorities(db: Session = Depends(get_db)):
    return db.query(PriorityLevel).order_by(PriorityLevel.sort_order).all()


@app.get("/languages")
def list_languages(db: Session = Depends(get_db)):
    return db.query(Language).all()


@app.get("/statuses")
def list_statuses(db: Session = Depends(get_db)):
    return db.query(TicketStatusModel).all()


@app.get("/resolution-types")
def list_resolution_types(db: Session = Depends(get_db)):
    return db.query(ResolutionType).all()


@app.get("/vehicles", response_model=List[VehicleNested])
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).all()


@app.get("/drivers", response_model=List[DriverNested])
def list_drivers(db: Session = Depends(get_db)):
    return db.query(Driver).options(joinedload(Driver.pii)).all()


@app.get("/staff", response_model=List[StaffRead])
def list_staff(db: Session = Depends(get_db)):
    return db.query(Staff).options(joinedload(Staff.pii)).all()


@app.get("/tickets", response_model=List[TicketSchema])
def list_tickets(
    unassigned: bool = False,
    operator_id: Optional[int] = None,
    status_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Ticket)
        .options(*TICKET_LOAD_OPTIONS)
        .filter(Ticket.is_active.is_(True))
    )

    if unassigned:
        query = query.filter(Ticket.operator_id.is_(None))
    elif operator_id:
        query = query.filter(Ticket.operator_id == operator_id)

    if status_id:
        query = query.filter(Ticket.status_id == status_id)

    tickets = query.order_by(Ticket.created_at.desc()).offset(skip).limit(limit).all()

    result = []
    for ticket in tickets:
        result.append(_prepare_ticket_response(ticket))

    return result
@app.post("/tickets/ai-suggestion", response_model=AISuggestionResponse)
async def generate_ai_suggestion(req: AISuggestionRequest):
    from src.bot.ai_service import AIService
    from src.bot.prompts import ISSUE_RAG_SOLUTION_PROMPT
    from litellm import acompletion
    import os
    
    ai = AIService()
    context_guidelines = await ai.rag.retrieve_context(query=req.description, top_k=2)
    prompt = ISSUE_RAG_SOLUTION_PROMPT.format(
        context=context_guidelines,
        text=req.description,
        category_id=req.ticket_category_id,
        priority_id=req.priority_level_id,
        title=req.title,
    )
    response = await acompletion(
        model=ai.rag_model,
        messages=[{"role": "user", "content": prompt}],
        api_key=os.getenv("LLM_API_KEY"),
    )
    ai_suggestion = response.choices[0].message.content.strip()
    return AISuggestionResponse(ai_suggestion=ai_suggestion)


@app.post("/tickets", response_model=TicketSchema, status_code=status.HTTP_201_CREATED)
def create_ticket(data: TicketCreate, db: Session = Depends(get_db)):
    try:
        new_ticket = Ticket(
            vehicle_id=data.vehicle_id,
            driver_id=data.driver_id,
            ticket_category_id=data.ticket_category_id,
            priority_level_id=data.priority_level_id,
            status_id=data.status_id,
            original_message_lang_id=data.original_message_lang_id,
            title=data.title,
            description=data.description,
            original_message=data.original_message,
            ai_suggestion=data.ai_suggestion,
            source="WEB",
        )
        db.add(new_ticket)
        db.flush()

        history = TicketHistory(
            ticket_id=new_ticket.id,
            event_type_id=get_event_type_id(db, "TICKET_CREATED"),
            event_payload={
                "vehicle_id": new_ticket.vehicle_id,
                "driver_id": new_ticket.driver_id,
                "ticket_category_id": new_ticket.ticket_category_id,
                "priority_level_id": new_ticket.priority_level_id,
                "status_id": new_ticket.status_id,
                "ai_suggestion": new_ticket.ai_suggestion,
                "source": new_ticket.source,
            },
        )
        db.add(history)
        db.commit()
        db.refresh(new_ticket)

        # Reload with relationships for schema labels
        ticket = (
            db.query(Ticket)
            .options(*TICKET_LOAD_OPTIONS)
            .filter(Ticket.id == new_ticket.id)
            .first()
        )
        return _prepare_ticket_response(ticket)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = (
        db.query(Ticket)
        .options(*TICKET_LOAD_OPTIONS)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )
    return _prepare_ticket_response(ticket)


@app.patch("/tickets/{ticket_id}", response_model=TicketSchema)
def update_ticket(
    ticket_id: int,
    data: TicketUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .options(*TICKET_LOAD_OPTIONS)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    update_data = data.model_dump(exclude_unset=True, exclude={"staff_id"})
    updates = {}
    for key, value in update_data.items():
        old_val = getattr(ticket, key)
        if old_val != value:
            updates[key] = {"old": old_val, "new": value}
            setattr(ticket, key, value)

    if updates:
        if "status_id" in updates:
            history_status = TicketHistory(
                ticket_id=ticket.id,
                staff_id=data.staff_id,
                event_type_id=get_event_type_id(db, "STATUS_CHANGED"),
                event_payload={
                    "old_status_id": updates["status_id"]["old"],
                    "new_status_id": updates["status_id"]["new"],
                },
            )
            db.add(history_status)

        if "operator_id" in updates:
            history_assigned = TicketHistory(
                ticket_id=ticket.id,
                staff_id=data.staff_id,
                event_type_id=get_event_type_id(db, "ASSIGNED"),
                event_payload={
                    "field": "operator_id",
                    "old_staff_id": updates["operator_id"]["old"],
                    "new_staff_id": updates["operator_id"]["new"],
                },
            )
            db.add(history_assigned)

        other_updates = {
            k: v for k, v in updates.items() if k not in ("status_id", "operator_id")
        }
        if other_updates:
            history_modified = TicketHistory(
                ticket_id=ticket.id,
                staff_id=data.staff_id,
                event_type_id=get_event_type_id(db, "TICKET_MODIFIED"),
                event_payload={"updates": other_updates},
            )
            db.add(history_modified)
    
    db.commit()
    db.refresh(ticket)

    if "status_id" in updates:
        background_tasks.add_task(notify_driver_status_change, ticket.id)

    return _prepare_ticket_response(ticket)


@app.patch("/tickets/{ticket_id}/status")
def update_ticket_status(
    ticket_id: int,
    data: TicketStatusUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    status_obj = (
        db.query(TicketStatusModel)
        .filter(TicketStatusModel.name == data.status)
        .first()
    )
    if not status_obj:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status"
        )

    status_id = status_obj.id
    old_status = ticket.status_id
    ticket.status_id = status_id
    if status_obj.name in ("RESOLVED", "CLOSED"):
        ticket.resolved_at = ticket.resolved_at or datetime.now(timezone.utc)

    history = TicketHistory(
        ticket_id=ticket.id,
        staff_id=data.staff_id,
        event_type_id=get_event_type_id(db, "STATUS_CHANGED"),
        event_payload={"old_status_id": old_status, "new_status_id": status_id},
    )
    db.add(history)
    db.commit()
    db.refresh(ticket)

    background_tasks.add_task(notify_driver_status_change, ticket.id)

    return _prepare_ticket_response(ticket)





@app.patch("/tickets/{ticket_id}/operator", response_model=TicketSchema)
def update_ticket_operator(
    ticket_id: int,
    operator_id: Optional[int] = Body(None),
    staff_id: int = Body(...),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(Ticket)
        .options(*TICKET_LOAD_OPTIONS)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    if operator_id is not None:
        staff = (
            db.query(Staff)
            .filter(Staff.id == operator_id, Staff.is_active.is_(True))
            .first()
        )
        if not staff:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operator (Staff) not found or inactive",
            )

    try:
        old_operator = ticket.operator_id
        ticket.operator_id = operator_id

    if updates:
        history = TicketHistory(
            ticket_id=ticket_id,
            staff_id=staff_id,
            event_type_id=get_event_type_id(db, "ASSIGNED"),
            event_payload={
                "field": "operator_id",
                "old_staff_id": old_operator,
                "new_staff_id": operator_id,
            },
        )
        db.add(history)
        db.commit()
        db.refresh(ticket)
        return _prepare_ticket_response(ticket)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.patch("/tickets/{ticket_id}/resolve", response_model=TicketSchema)
def resolve_ticket(
    ticket_id: int,
    data: TicketResolve,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    old_status = ticket.status_id
    resolved_status = (
        db.query(TicketStatusModel).filter(TicketStatusModel.name == "Resolved").first()
    )

    ticket.resolution_type_id = data.resolution_type_id
    ticket.resolution_notes = data.resolution_notes
    ticket.status_id = resolved_status.id
    ticket.resolved_at = datetime.now(timezone.utc)

    history = TicketHistory(
        ticket_id=ticket.id,
        staff_id=data.staff_id,
        event_type_id=get_event_type_id(db, "STATUS_CHANGED"),
        event_payload={
            "old_status_id": old_status,
            "new_status_id": resolved_status.id,
        },
    )
    db.add(history)
    db.commit()
    db.refresh(ticket)

    background_tasks.add_task(notify_driver_status_change, ticket.id)

    # Reload relationships for nested schema formatting
    return _prepare_ticket_response(
        db.query(Ticket)
        .options(*TICKET_LOAD_OPTIONS)
        .filter(Ticket.id == ticket.id)
        .first()
    )


@app.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    ticket.deleted_at = datetime.now(timezone.utc)
    ticket.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/ticket-history", response_model=List[HistorySchema])
def get_global_ticket_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return (
        db.query(TicketHistory)
        .options(joinedload(TicketHistory.event_type))
        .order_by(TicketHistory.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@app.get("/tickets/{ticket_id}/history", response_model=List[HistorySchema])
def get_ticket_history(
    ticket_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return (
        db.query(TicketHistory)
        .options(
            joinedload(TicketHistory.event_type),
            joinedload(TicketHistory.staff).joinedload(Staff.pii)
        )
        .filter(TicketHistory.ticket_id == ticket_id)
        .order_by(TicketHistory.created_at.asc(), TicketHistory.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@app.get("/tickets/{ticket_id}/comments", response_model=List[CommentSchema])
def get_ticket_comments(ticket_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Comment)
        .filter(Comment.ticket_id == ticket_id, Comment.is_active.is_(True))
        .order_by(Comment.created_at.asc())
        .all()
    )


@app.post("/tickets/{ticket_id}/comments", response_model=CommentSchema)
def add_ticket_comment(
    ticket_id: int, data: CommentCreate, db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.is_active.is_(True))
        .first()
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found"
        )

    staff = db.query(Staff).filter(Staff.id == data.staff_id).first()
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid staff_id provided."
        )

    new_comment = Comment(ticket_id=ticket_id, staff_id=data.staff_id, body=data.body)
    db.add(new_comment)
    db.flush()

    history = TicketHistory(
        ticket_id=ticket_id,
        staff_id=data.staff_id,
        event_type_id=get_event_type_id(db, "COMMENT_ADDED"),
        event_payload={
            "comment_id": new_comment.id,
            "body": data.body[:50] + ("..." if len(data.body) > 50 else "")
        },
    )
    db.add(history)
    db.commit()
    db.refresh(new_comment)
    return new_comment


@app.patch("/tickets/{ticket_id}/comments/{comment_id}", response_model=CommentSchema)
def update_ticket_comment(
    ticket_id: int, comment_id: int, data: CommentUpdate, db: Session = Depends(get_db)
):
    comment = (
        db.query(Comment)
        .filter(
            Comment.id == comment_id,
            Comment.ticket_id == ticket_id,
            Comment.is_active.is_(True),
        )
        .first()
    )
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        )

    comment.body = data.body
    comment.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(comment)
    return comment


@app.delete(
    "/tickets/{ticket_id}/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_ticket_comment(
    ticket_id: int, comment_id: int, db: Session = Depends(get_db)
):
    comment = (
        db.query(Comment)
        .filter(
            Comment.id == comment_id,
            Comment.ticket_id == ticket_id,
            Comment.is_active.is_(True),
        )
        .first()
    )
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        )

    comment.deleted_at = datetime.now(timezone.utc)
    comment.is_active = False

    history = TicketHistory(
        ticket_id=ticket_id,
        staff_id=comment.staff_id,
        event_type_id=get_event_type_id(db, "COMMENT_DELETED"),
        event_payload={
            "comment_id": comment_id,
            "body": comment.body[:50] + ("..." if len(comment.body) > 50 else "")
        }
    )
    db.add(history)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/tickets/{ticket_id}/attachments")
async def upload_ticket_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    staff_id: int = Query(...),
    db: Session = Depends(get_db)
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.is_active.is_(True)).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    staff = db.query(Staff).filter(Staff.id == staff_id, Staff.is_active.is_(True)).first()
    if not staff:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid staff_id provided.")

    file_bytes = await file.read()
    content_type = file.content_type or "application/octet-stream"
    original_name = file.filename or "uploaded_file"

    s3_key = await upload_file_to_s3(file_bytes, original_name, content_type)

    attachment = Attachment(
        ticket_id=ticket_id,
        uploaded_by_staff_id=staff_id,
        s3_object_key=s3_key,
        file_name=original_name,
        file_type=content_type
    )
    db.add(attachment)

    db.commit()
    db.refresh(attachment)

    return {"message": "Attachment uploaded successfully", "s3_object_key": s3_key, "attachment_id": attachment.id}

@app.get("/tickets/attachments/{attachment_id}/download")
async def download_ticket_attachment(attachment_id: int, db: Session = Depends(get_db)):
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id, Attachment.is_active.is_(True)).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    async def stream_generator():
        async with get_s3_client() as client:
            try:
                response = await client.get_object(Bucket=AWS_S3_BUCKET, Key=attachment.s3_object_key)
                body = response["Body"]
                while True:
                    chunk = await body.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
            except Exception as e:
                print(f"Error streaming from S3: {e}")

    return StreamingResponse(
        stream_generator(),
        media_type=attachment.file_type or "application/octet-stream"
    )

# --- 2. DRIVERS ---
@app.post("/drivers", status_code=status.HTTP_201_CREATED)
def create_driver(data: DriverCreate, db: Session = Depends(get_db)):
    try:
        # 1. Create Pseudonymized Driver Record
        driver = Driver(telegram_chat_id=data.telegram_chat_id)
        db.add(driver)
        db.flush()  # Populate ID

        # 2. Create PII record in Vault
        pii = DriverPII(
            driver_id=driver.id,
            full_name=data.full_name,
            phone_number=data.phone_number,
        )
        db.add(pii)
        db.commit()
        return {"id": driver.id, "telegram_chat_id": driver.telegram_chat_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# Logic for Managers
@app.get("/analytics/summary", response_model=AnalyticsSummary)
def get_analytics_summary(db: Session = Depends(get_db)):
    try:
        # 1. Overall Categories Breakdown
        category_stats = (
            db.query(TicketCategoryModel.name, func.count(Ticket.id))
            .outerjoin(
                Ticket,
                and_(
                    Ticket.ticket_category_id == TicketCategoryModel.id,
                    Ticket.is_active.is_(True),
                ),
            )
            .group_by(TicketCategoryModel.name)
            .order_by(TicketCategoryModel.name)
            .all()
        )

        # 2. This Month Categories Breakdown
        now = datetime.now(timezone.utc)
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        current_month_stats = (
            db.query(TicketCategoryModel.name, func.count(Ticket.id))
            .outerjoin(
                Ticket,
                and_(
                    Ticket.ticket_category_id == TicketCategoryModel.id,
                    Ticket.is_active.is_(True),
                    Ticket.created_at >= first_of_month,
                ),
            )
            .group_by(TicketCategoryModel.name)
            .order_by(TicketCategoryModel.name)
            .all()
        )

        # 3. Status Breakdown
        status_stats = (
            db.query(TicketStatusModel.name, func.count(Ticket.id))
            .outerjoin(
                Ticket,
                and_(
                    Ticket.status_id == TicketStatusModel.id, Ticket.is_active.is_(True)
                ),
            )
            .group_by(TicketStatusModel.name)
            .order_by(TicketStatusModel.name)
            .all()
        )

        # 4. Monthly Solved History
        solved_history = (
            db.query(
                func.to_char(Ticket.resolved_at, "YYYY-MM").label("month"),
                func.count(Ticket.id).label("count"),
            )
            .filter(
                Ticket.resolved_at.isnot(None),
                Ticket.is_active.is_(True),
            )
            .group_by("month")
            .all()
        )

        # Generate last 6 months for guaranteed zero-filled timeline on the chart
        recent_months = []
        for i in range(5, -1, -1):
            m = now.month - i
            y = now.year
            if m <= 0:
                m += 12
                y -= 1
            recent_months.append(f"{y}-{m:02d}")

        monthly_map = {m: 0 for m in recent_months}
        for row in solved_history:
            if row.month:
                monthly_map[row.month] = row.count

        # Ensure sort order chronological
        monthly_map = dict(sorted(monthly_map.items()))

        return {
            "categories": {name: count for name, count in category_stats},
            "categories_monthly": {name: count for name, count in current_month_stats},
            "statuses": {name: count for name, count in status_stats},
            "monthly_solved": monthly_map,
        }
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@app.post("/admin/upload-pdf", response_model=List[RAGUploadResponse])
async def upload_rag_pdf(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    uploaded_by_staff_id: Optional[int] = Form(None),
    document_category_id: Optional[int] = Form(None),
    db: Session = Depends(get_db)
):
    """Upload multiple PDFs (manager) -> store in S3 -> trigger ingestion into pgvector in background -> save metadata to DB."""
    category_id = document_category_id if document_category_id and document_category_id > 0 else None
    uploaded_by_id = uploaded_by_staff_id if uploaded_by_staff_id and uploaded_by_staff_id > 0 else None

    responses = []
    for file in files:
        content = await file.read()
        filename = file.filename or "uploaded.pdf"

        s3_key = await upload_file_to_s3(content, filename, file.content_type or "application/pdf")
        print(f"[Upload] Saved to S3 key: {s3_key}")

        background_tasks.add_task(build_vector_database, pdf_bytes=content, s3_key=s3_key)

        try:
            rag_doc = RAGDocument(
                s3_object_key=s3_key,
                file_name=filename,
                uploaded_by_staff_id=uploaded_by_id,
                document_category_id=category_id
            )
            db.add(rag_doc)
            db.commit()
            db.refresh(rag_doc)
        except Exception as e:
            print(f"[Upload] Database metadata save failed: {e}")
            db.rollback()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Database metadata save failed: {e}")

        responses.append(RAGUploadResponse(
            message="Uploaded and processing in background",
            s3_object_key=s3_key
        ))

    return responses


@app.get("/admin/documents", response_model=List[RAGDocumentResponse])
def list_rag_documents(db: Session = Depends(get_db)):
    """List all RAG documents metadata."""
    docs = db.query(RAGDocument).order_by(RAGDocument.id.desc()).all()
    return docs


@app.get("/admin/documents/{document_id}/download")
async def download_rag_document(document_id: int, db: Session = Depends(get_db)):
    """Proxy download/view for RAG documents."""
    doc = db.query(RAGDocument).filter(RAGDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    async def stream_generator():
        async with get_s3_client() as client:
            try:
                response = await client.get_object(Bucket=AWS_S3_BUCKET, Key=doc.s3_object_key)
                body = response["Body"]
                while True:
                    chunk = await body.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
            except Exception as e:
                print(f"Error streaming document: {e}")

    headers = {
        "Content-Disposition": f'inline; filename="{doc.file_name}"'
    }
    return StreamingResponse(
        stream_generator(),
        media_type="application/pdf",
        headers=headers
    )


@app.delete("/admin/documents/{document_id}")
async def delete_rag_document(document_id: int, db: Session = Depends(get_db)):
    """Delete a RAG document from DB, S3, and delete its chunks from pgvector embeddings table."""
    doc = db.query(RAGDocument).filter(RAGDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    s3_key = doc.s3_object_key

    # 1. Delete matching chunks from vector database table
    table_name = os.getenv("PGVECTOR_TABLE", "embeddings")
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        try:
            import psycopg2
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(f"DELETE FROM {table_name} WHERE id LIKE %s;", (f"{s3_key}#%",))
                    conn.commit()
            print(f"[Delete] Removed chunks for s3_key: {s3_key}")
        except Exception as e:
            print(f"[Delete] Failed to delete chunks from vector db: {e}")

    # 2. Delete file from S3
    try:
        async with get_s3_client() as client:
            await client.delete_object(Bucket=AWS_S3_BUCKET, Key=s3_key)
        print(f"[Delete] Deleted S3 object: {s3_key}")
    except Exception as e:
        print(f"[Delete] Failed to delete from S3: {e}")

    # 3. Delete from relational DB
    db.delete(doc)
    db.commit()

    return {"message": "Document and all associated vector chunks successfully deleted"}

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
