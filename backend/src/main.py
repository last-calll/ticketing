import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, text
from typing import List
import json
from datetime import datetime, timezone

from src.database import engine, get_db
from src.models import (
    Base,
    Ticket,
    TicketCategory,
    TicketHistory,
    PriorityLevel,
    TicketStatus as TicketStatusModel,
)
from src.schemas import (
    TicketCreate,
    Ticket as TicketSchema,
    TicketCategory as TicketCategorySchema,
    PriorityLevel as PriorityLevelSchema,
    TicketStatusUpdate,
    AnalyticsSummary,
)
from dotenv import load_dotenv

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
    from src.database import SessionLocal

    with SessionLocal() as db:
        if db.query(PriorityLevel).count() == 0:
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
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "online"}


# --- 1. TICKETS ---
@app.get("/tickets")
def get_tickets(db: Session = Depends(get_db)):
    tickets = (
        db.query(Ticket)
        .options(
            joinedload(Ticket.priority_level),
            joinedload(Ticket.status),
            joinedload(Ticket.ticket_category),
            joinedload(Ticket.vehicle),
        )
        .filter(Ticket.deleted_at.is_(None))
        .all()
    )

    # Transform to include the joined data
    result = []
    for ticket in tickets:
        # Parse title and description from original_message
        original_message = ticket.original_message or ""
        title = ""
        description = ""
        
        if "\nDescription:" in original_message:
            parts = original_message.split("\nDescription:", 1)
            if len(parts) == 2:
                title_part = parts[0]
                description = parts[1].strip()
                if title_part.startswith("Title:"):
                    title = title_part[6:].strip()
                else:
                    title = title_part.strip()
        elif "Title:" in original_message:
            # Handle case where there's Title: but no Description:
            if original_message.startswith("Title:"):
                title = original_message[6:].strip()
            else:
                title = original_message
        else:
            # For mock data or plain messages, use as title
            title = original_message
            description = ""
        
        ticket_dict = {
            "id": ticket.id,
            "vehicle_id": ticket.vehicle_id,
            "driver_id": ticket.driver_id,
            "operator_id": ticket.operator_id,
            "assignee_id": ticket.assignee_id,
            "ticket_category_id": ticket.ticket_category_id,
            "priority_level_id": ticket.priority_level_id,
            "status_id": ticket.status_id,
            "resolution_type_id": ticket.resolution_type_id,
            "title": title,
            "description": description,
            "original_message": ticket.original_message,
            "description_translated": ticket.description_translated,
            "ai_suggestion": ticket.ai_suggestion,
            "resolution_notes": ticket.resolution_notes,
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
            "resolved_at": ticket.resolved_at,
            "deleted_at": ticket.deleted_at,
            "is_active": ticket.is_active,
            # Add the joined data
            "priority": ticket.priority_level.code if ticket.priority_level else None,
            "status": ticket.status.name if ticket.status else None,
            "category": ticket.ticket_category.name if ticket.ticket_category else None,
            "vehicle": ticket.vehicle.license_plate if ticket.vehicle else None,
        }
        result.append(ticket_dict)

    return result


@app.get("/priorities", response_model=List[PriorityLevelSchema])
def get_priorities(db: Session = Depends(get_db)):
    return (
        db.query(PriorityLevel)
        .order_by(PriorityLevel.sort_order.asc(), PriorityLevel.id.asc())
        .all()
    )


@app.post("/create-ticket")
def create_ticket(data: TicketCreate, db: Session = Depends(get_db)):
    try:
        new_ticket = Ticket(
            vehicle_id=data.vehicle_id,
            driver_id=data.driver_id,
            ticket_category_id=data.ticket_category_id,
            priority_level_id=data.priority_level_id,
            status_id=data.status_id,
            original_message_lang_id=data.original_message_lang_id,
            original_message=data.original_message,
        )
        db.add(new_ticket)
        db.commit()
        db.refresh(new_ticket)

        event_payload = {
            "event": "ticket_created",
            "vehicle_id": new_ticket.vehicle_id,
            "priority_level_id": new_ticket.priority_level_id,
            "old_status": None,
            "new_status_id": new_ticket.status_id,
        }

        history = TicketHistory(
            ticket_id=new_ticket.id,
            event_type=json.dumps(event_payload),
            staff_id=None,
        )
        db.add(history)
        db.commit()

        return {"message": "Success", "id": new_ticket.id}

    except Exception as e:
        db.rollback()
        print(f"DB Error: {e}")
        raise HTTPException(status_code=400, detail="Could not create ticket")


@app.patch("/tickets/{ticket_id}/status")
def update_ticket_status(
    ticket_id: int, data: TicketStatusUpdate, db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.ticket_category))
        .filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None))
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Normalize incoming payloads for compatibility with the frontend.
    status_id = data.status_id
    if status_id is None and data.new_status:
        status = (
            db.query(TicketStatusModel)
            .filter(TicketStatusModel.name == data.new_status)
            .first()
        )
        if not status:
            raise HTTPException(status_code=404, detail=f"Status '{data.new_status}' not found")
        status_id = status.id

    staff_id = data.staff_id if data.staff_id is not None else data.changed_by_id
    if staff_id is None:
        staff_id = 1

    if status_id is None:
        raise HTTPException(status_code=422, detail="status_id or new_status is required")

    if ticket.status_id == status_id:
        return {"message": "No status change", "ticket_id": ticket_id}

    try:
        old_status_id = ticket.status_id
        ticket.status_id = status_id

        event_payload = {
            "event": "status_change",
            "old_status_id": old_status_id,
            "new_status_id": status_id,
        }

        history = TicketHistory(
            ticket_id=ticket.id,
            staff_id=staff_id,
            event_type_id=2,
            event_payload=event_payload,
        )

        db.add(history)
        db.commit()

        return {"message": "Status updated", "ticket_id": ticket.id}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Could not update ticket status: {str(exc)}")


@app.delete("/tickets/{ticket_id}")
def delete_ticket(
    ticket_id: int, changed_by_id: int = 1, db: Session = Depends(get_db)
):
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None))
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    try:
        ticket.deleted_at = datetime.utcnow()

        db.commit()
        return {"message": "Ticket deleted", "ticket_id": ticket.id}
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not delete ticket")


@app.get("/ticket-history")
def get_ticket_history(db: Session = Depends(get_db)):
    rows = (
        db.query(TicketHistory)
        .options(joinedload(TicketHistory.ticket).joinedload(Ticket.ticket_category))
        .order_by(TicketHistory.created_at.desc())
        .all()
    )

    result = []
    for row in rows:
        payload = None
        if row.event_type:
            try:
                parsed = json.loads(row.event_type)
                if isinstance(parsed, dict):
                    payload = parsed
            except json.JSONDecodeError:
                payload = None

        category_name = None
        if payload and payload.get("category_name"):
            category_name = payload.get("category_name")
        elif row.ticket and row.ticket.ticket_category:
            category_name = row.ticket.ticket_category.name

        result.append(
            {
                "id": row.id,
                "ticket_id": row.ticket_id,
                "changed_by_id": row.changed_by_id,
                "old_status": row.old_status,
                "new_status": row.new_status,
                "event": payload.get("event") if payload else row.event_type,
                "ticket_title": payload.get("ticket_title")
                if payload
                else (row.ticket.title if row.ticket else None),
                "vehicle_id": payload.get("vehicle_id")
                if payload
                else (row.ticket.vehicle_id if row.ticket else None),
                "category_id": payload.get("category_id")
                if payload
                else (row.ticket.category_id if row.ticket else None),
                "category_name": category_name,
                "priority": payload.get("priority")
                if payload
                else (row.ticket.priority if row.ticket else None),
                "created_at": row.created_at,
            }
        )

    return result


# --- 2. CATEGORIES ---
@app.get("/categories", response_model=List[TicketCategorySchema])
def get_categories(db: Session = Depends(get_db)):
    return db.query(TicketCategory).all()


# Logic for Managers
@app.get("/analytics/summary", response_model=AnalyticsSummary)
def get_analytics_summary(db: Session = Depends(get_db)):
    try:
        # 1. Overall Categories Breakdown
        category_stats = (
            db.query(TicketCategory.name, func.count(Ticket.id))
            .join(Ticket, Ticket.ticket_category_id == TicketCategory.id)
            .group_by(TicketCategory.name)
            .all()
        )

        # 2. This Month Categories Breakdown
        now = datetime.now(timezone.utc)
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        current_month_stats = (
            db.query(TicketCategory.name, func.count(Ticket.id))
            .join(Ticket, Ticket.ticket_category_id == TicketCategory.id)
            .filter(Ticket.created_at >= first_of_month)
            .group_by(TicketCategory.name)
            .all()
        )

        # 3. Status Breakdown
        status_stats = (
            db.query(TicketStatusModel.name, func.count(Ticket.id))
            .join(Ticket, Ticket.status_id == TicketStatusModel.id)
            .group_by(TicketStatusModel.name)
            .all()
        )

        # 4. Monthly Solved History
        solved_history = (
            db.query(
                func.to_char(Ticket.resolved_at, "YYYY-MM").label("month"),
                func.count(Ticket.id).label("count"),
            )
            .join(TicketStatusModel, Ticket.status_id == TicketStatusModel.id)
            .filter(TicketStatusModel.name == "CLOSED", Ticket.resolved_at.isnot(None))
            .group_by("month")
            .all()
        )

        monthly_map = {row.month: row.count for row in solved_history if row.month}

        return {
            "categories": {name: count for name, count in category_stats},
            "categories_monthly": {name: count for name, count in current_month_stats},
            "statuses": {name: count for name, count in status_stats},
            "monthly_solved": monthly_map,
        }
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
