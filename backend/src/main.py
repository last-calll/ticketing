import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from typing import List
import json

from src.database import engine, get_db
from src.models import Base, Ticket, Category, TicketHistory
from src.schemas import (
    TicketCreate,
    Ticket as TicketSchema,
    Category as CategorySchema,
    TicketStatusUpdate,
)
from src.models.types import TicketStatus

# Create tables immediately on start
Base.metadata.create_all(bind=engine)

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
@app.get("/tickets", response_model=List[TicketSchema])
def get_tickets(db: Session = Depends(get_db)):
    return db.query(Ticket).options(joinedload(Ticket.history)).all()

@app.post("/create-ticket")
def create_ticket(data: TicketCreate, db: Session = Depends(get_db)):
    try:
        new_ticket = Ticket(
            title=data.title,
            description=data.description,
            vehicle_id=data.vehicle_id,
            category_id=data.category_id,
            creator_id=data.creator_id,
            priority=data.priority,
            status=TicketStatus.OPEN
        )
        db.add(new_ticket)
        db.commit()
        db.refresh(new_ticket)

        event_payload = {
            "event": "created",
            "ticket_title": new_ticket.title,
            "vehicle_id": new_ticket.vehicle_id,
            "category_id": new_ticket.category_id,
            "priority": new_ticket.priority.value,
            "old_status": None,
            "new_status": TicketStatus.OPEN.value,
        }

        history = TicketHistory(
            ticket_id=new_ticket.id,
            old_status=None,
            new_status=TicketStatus.OPEN.value,
            event_type=json.dumps(event_payload),
            changed_by_id=data.creator_id,
        )
        db.add(history)
        db.commit()

        return {"message": "Success", "id": new_ticket.id}

    except Exception as e:
        db.rollback()
        print(f"DB Error: {e}")
        raise HTTPException(status_code=400, detail="Could not create ticket")

@app.patch("/tickets/{ticket_id}/status")
def update_ticket_status(ticket_id: int, data: TicketStatusUpdate, db: Session = Depends(get_db)):
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.category))
        .filter(Ticket.id == ticket_id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    old_status = ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status)
    new_status = data.new_status.value

    if old_status == new_status:
        return {"message": "No status change", "ticket_id": ticket_id}

    try:
        ticket.status = data.new_status

        event_payload = {
            "event": "status_change",
            "ticket_title": ticket.title,
            "vehicle_id": ticket.vehicle_id,
            "category_id": ticket.category_id,
            "category_name": ticket.category.name if ticket.category else None,
            "priority": ticket.priority.value,
            "old_status": old_status,
            "new_status": new_status,
        }

        history = TicketHistory(
            ticket_id=ticket.id,
            changed_by_id=data.changed_by_id,
            old_status=old_status,
            new_status=new_status,
            event_type=json.dumps(event_payload),
        )

        db.add(history)
        db.commit()

        return {"message": "Status updated", "ticket_id": ticket.id, "old_status": old_status, "new_status": new_status}
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not update ticket status")

@app.get("/ticket-history")
def get_ticket_history(db: Session = Depends(get_db)):
    rows = (
        db.query(TicketHistory)
        .options(joinedload(TicketHistory.ticket).joinedload(Ticket.category))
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
        elif row.ticket and row.ticket.category:
            category_name = row.ticket.category.name

        result.append({
            "id": row.id,
            "ticket_id": row.ticket_id,
            "changed_by_id": row.changed_by_id,
            "old_status": row.old_status,
            "new_status": row.new_status,
            "event": payload.get("event") if payload else row.event_type,
            "ticket_title": payload.get("ticket_title") if payload else (row.ticket.title if row.ticket else None),
            "vehicle_id": payload.get("vehicle_id") if payload else (row.ticket.vehicle_id if row.ticket else None),
            "category_id": payload.get("category_id") if payload else (row.ticket.category_id if row.ticket else None),
            "category_name": category_name,
            "priority": payload.get("priority") if payload else (row.ticket.priority.value if row.ticket else None),
            "created_at": row.created_at,
        })

    return result

# --- 2. CATEGORIES ---
@app.get("/categories", response_model=List[CategorySchema])
def get_categories(db: Session = Depends(get_db)):
    return db.query(Category).all()

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
