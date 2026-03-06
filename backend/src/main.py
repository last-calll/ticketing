import uvicorn
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from src.database import engine, Base, get_db
from src.models.ticket import Ticket as TicketModel
from src.models.user import User as UserModel
from src.schemas.ticket import TicketCreate, Ticket as TicketSchema

Base.metadata.create_all(bind=engine)

app = FastAPI()

# CORS settings
origins = [
    "http://localhost:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "API is running and connected to DB"}


# 5. POST route to save to the real Database
@app.post("/create-ticket")
def create_ticket(ticket_data: TicketCreate, db: Session = Depends(get_db)):
    # Create the database object
    new_ticket = TicketModel(
        driver_name=ticket_data.driver_name,
        vehicle_id=ticket_data.vehicle_id,
        issue=ticket_data.issue
    )

    # Save to PostgreSQL
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    return {
        "message": "Ticket saved to Database!",
        "id": new_ticket.id,
        "driver": new_ticket.driver_name
    }


if __name__ == "__main__":
    # Note: we use "src.main:app" so the reloader works inside Docker
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)