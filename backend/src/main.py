import uvicorn
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from src.database import engine, get_db
from src.models import Base, Ticket, Category, TicketHistory
from src.schemas import TicketCreate, Ticket as TicketSchema, Category as CategorySchema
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
    return db.query(Ticket).all()

@app.post("/create-ticket")
def create_ticket(data: TicketCreate, db: Session = Depends(get_db)):
    try:
        # Create Ticket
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

        # Log History
        history = TicketHistory(
            ticket_id=new_ticket.id,
            new_status=TicketStatus.OPEN,
            event_type="created",
            changed_by_id=data.creator_id
        )
        db.add(history)
        db.commit()

        return {"message": "Success", "id": new_ticket.id}

    except Exception as e:
        db.rollback()
        print(f"DB Error: {e}")
        raise HTTPException(status_code=400, detail="Could not create ticket")

# --- 2. CATEGORIES ---
@app.get("/categories", response_model=List[CategorySchema])
def get_categories(db: Session = Depends(get_db)):
    return db.query(Category).all()

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)