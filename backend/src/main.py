import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List
import json
from datetime import datetime, timezone

from src.database import engine, get_db
from src.models import Base, Ticket, Category, TicketHistory, PriorityLevel
from src.schemas import (
    TicketCreate,
    Ticket as TicketSchema,
    Category as CategorySchema,
    PriorityLevel as PriorityLevelSchema,
    TicketStatusUpdate,
    AnalyticsSummary
)
from src.models.types import TicketStatus

import os
import sys
from fastapi import Request
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from litellm import completion

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME")

tg_app = None
if TOKEN and LLM_API_KEY and LLM_MODEL_NAME:
    tg_app = Application.builder().token(TOKEN).build()

@asynccontextmanager
async def lifespan(app: FastAPI):
    if tg_app:
        await tg_app.initialize()
    yield

# Create tables immediately on start
Base.metadata.create_all(bind=engine)

def _ensure_schema():
    """Non-destructive schema tweaks for dev environments (no migrations yet)."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())

    # `tickets.deleted_at` (soft-delete)
    if "tickets" in table_names:
        cols = {c["name"] for c in inspector.get_columns("tickets")}
        if "deleted_at" not in cols:
            col_type = "DATETIME" if engine.dialect.name == "sqlite" else "TIMESTAMP"
            with engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE tickets ADD COLUMN deleted_at {col_type}"))


_ensure_schema()

def _ensure_seed_data():
    from src.database import SessionLocal

    with SessionLocal() as db:
        if db.query(PriorityLevel).count() == 0:
            db.add_all([
                PriorityLevel(code="LOW", label="Low", sort_order=10),
                PriorityLevel(code="MEDIUM", label="Medium", sort_order=20),
                PriorityLevel(code="HIGH", label="High", sort_order=30),
                PriorityLevel(code="URGENT", label="Urgent", sort_order=40),
            ])
            db.commit()


_ensure_seed_data()

app = FastAPI(title="Logistics Ticketing", lifespan=lifespan)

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
    return db.query(Ticket).filter(Ticket.deleted_at.is_(None)).all()


@app.get("/priorities", response_model=List[PriorityLevelSchema])
def get_priorities(db: Session = Depends(get_db)):
    return db.query(PriorityLevel).order_by(PriorityLevel.sort_order.asc(), PriorityLevel.id.asc()).all()

@app.post("/create-ticket")
def create_ticket(data: TicketCreate, db: Session = Depends(get_db)):
    try:
        priority = (
            db.query(PriorityLevel)
            .filter(PriorityLevel.code == data.priority)
            .first()
        )
        if not priority:
            raise HTTPException(status_code=400, detail="Invalid priority")

        new_ticket = Ticket(
            title=data.title,
            description=data.description,
            vehicle_id=data.vehicle_id,
            category_id=data.category_id,
            creator_id=data.creator_id,
            priority=priority.code,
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
            "priority": new_ticket.priority,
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
        .filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None))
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
            "priority": ticket.priority,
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


@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int, changed_by_id: int = 1, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None)).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    try:
        ticket.deleted_at = datetime.utcnow()

        event_payload = {
            "event": "deleted",
            "ticket_title": ticket.title,
            "vehicle_id": ticket.vehicle_id,
            "category_id": ticket.category_id,
            "priority": ticket.priority,
            "old_status": ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status),
            "new_status": None,
        }

        history = TicketHistory(
            ticket_id=ticket.id,
            old_status=event_payload["old_status"],
            new_status=event_payload["old_status"],
            event_type=json.dumps(event_payload),
            changed_by_id=changed_by_id,
        )
        db.add(history)
        db.commit()
        return {"message": "Ticket deleted", "ticket_id": ticket.id}
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not delete ticket")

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
            "priority": payload.get("priority") if payload else (row.ticket.priority if row.ticket else None),
            "created_at": row.created_at,
        })

    return result

# --- 2. CATEGORIES ---
@app.get("/categories", response_model=List[CategorySchema])
def get_categories(db: Session = Depends(get_db)):
    return db.query(Category).all()

# TELEGRAM

# LLM Logic
async def get_ai_response(user_text: str):
    """Fetches a response from any model defined in LLM_MODEL_NAME"""
    try:
        response = completion(
            model=LLM_MODEL_NAME,
            messages=[{"role": "user", "content": user_text}],
            api_key=LLM_API_KEY
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"🤯 Sorry, my brain glitched: {str(e)}"

#Telegram Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hello! I'm now powered by Mistral (via LiteLLM). Ask me anything!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Takes user text, sends to LLM, and replies with the result"""
    user_query = update.message.text
    
    # Send a "typing..." action so the user knows the AI is thinking
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    # Get the answer from Mistral/LiteLLM
    ai_answer = await get_ai_response(user_query)
    
    await update.message.reply_text(ai_answer)

# Register Handlers
if tg_app:
    tg_app.add_handler(CommandHandler("start", start))
    tg_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

# The Webhook Endpoint
@app.post("/webhook")
async def process_telegram_update(request: Request):
    if not tg_app:
        return {"status": "telegram not configured"}
    data = await request.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.process_update(update)
    return {"status": "ok"}

# Logic for Managers
@app.get("/analytics/summary", response_model=AnalyticsSummary)
def get_analytics_summary(db: Session = Depends(get_db)):
    try:

        
        # 1. Categories Breakdown
        category_stats = (
            db.query(Category.name, func.count(Ticket.id))
            .join(Ticket, Ticket.category_id == Category.id)
            .group_by(Category.name)
            .all()
        )

        # Current Month ONLY - Solved tickets
        now = datetime.now(timezone.utc)
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        current_month_stats = (
            db.query(Category.name, func.count(Ticket.id))
            .join(Ticket, Ticket.category_id == Category.id)
            .filter(Ticket.created_at >= first_of_month, Ticket.status == TicketStatus.CLOSED)
            .group_by(Category.name)
            .all()
        )

        # 2. Status Breakdown (Handling Enum to String conversion)
        status_stats = (
            db.query(Ticket.status, func.count(Ticket.id))
            .group_by(Ticket.status)
            .all()
        )

        # 3. Monthly stats (Python-side grouping to avoid SQL syntax errors)
        all_tickets = db.query(Ticket.created_at, Ticket.status).all()
        monthly_map = {}
        for t in all_tickets:
            # Only count as 'solved' if status is CLOSED
            status_str = t.status.value if hasattr(t.status, 'value') else str(t.status)
            if status_str == "CLOSED":
                month = t.created_at.strftime('%Y-%m')
                monthly_map[month] = monthly_map.get(month, 0) + 1

        return {
            "categories": {name: count for name, count in category_stats},
            "categories_monthly": {name: count for name, count in current_month_stats},
            "statuses": { (s.value if hasattr(s, 'value') else str(s)): c for s, c in status_stats },
            "monthly_solved": monthly_map
        }
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
