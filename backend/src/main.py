import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

origins = [
    "http://localhost:5173"  # change to whatever port the frontend is running on
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# This defines what data we expect from the driver
class Ticket(BaseModel):
    driver_name: str
    vehicle_id: str
    issue: str


# Local storage for testing (this resets when you restart the server)
tickets_db = []


@app.get("/tickets")
def get_tickets():
    return tickets_db


@app.post("/create-ticket")
def create_ticket(ticket: Ticket):
    tickets_db.append(ticket.dict())
    print(f"New Ticket: {ticket}")  # See it in your terminal
    return {"message": "Ticket logged successfully!", "data": ticket}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
