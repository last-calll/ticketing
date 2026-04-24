from src.database import SessionLocal, engine
from src.models import Base, User, Category, PriorityLevel, Ticket
from src.models.types import UserRole, TicketStatus
from datetime import datetime, timedelta, timezone
import random

def seed_db():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        try:
            # 0. Seed Priority Levels
            if db.query(PriorityLevel).count() == 0:
                db.add_all([
                    PriorityLevel(code="LOW", label="Low", sort_order=10),
                    PriorityLevel(code="MEDIUM", label="Medium", sort_order=20),
                    PriorityLevel(code="HIGH", label="High", sort_order=30),
                    PriorityLevel(code="URGENT", label="Urgent", sort_order=40),
                ])

            # 1. Seed Categories
            if db.query(Category).count() == 0:
                db.add_all([
                    Category(name="Technical", description="Mechanical issues", default_priority="HIGH"),
                    Category(name="Customs", description="Paperwork", default_priority="MEDIUM"),
                    Category(name="Route Change", description="Pathing issues", default_priority="LOW")
                ])
            
            db.commit() # Commit so we can reference IDs
            
            # 2. Seed Admin
            if not db.query(User).filter_by(id=1).first():
                db.add(User(id=1, email="admin@test.com", hashed_password="123", role=UserRole.ADMIN))

            # 3. Seed Mock Tickets (The missing piece!)
            if db.query(Ticket).count() < 15:
                categories = db.query(Category).all()
                priorities = ["LOW", "MEDIUM", "HIGH", "URGENT"]
                statuses = [TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.CLOSED]
                
                descriptions = [
                    "Engine failure on highway",
                    "Flat tire needs replacement",
                    "GPS system malfunction",
                    "Fuel pump issue",
                    "Brake system warning",
                    "Overheating problem",
                    "Transmission slipping",
                    "Electrical fault in dashboard",
                    "Cargo door won't close",
                    "Suspension damage from pothole",
                    "Delayed due to customs paperwork",
                    "Route blocked by construction",
                    "Weather delay causing issues",
                    "Driver reported sick",
                    "Vehicle stuck in mud"
                ]
                
                
                for i in range(15):
                    # force 8 tickets to be in the last 20 days (Current Month)
                    # Randomize dates over the last 3 months
                    if i < 8:
                        random_days_ago = random.randint(0, 20)
                    else:
                        random_days_ago = random.randint(21, 90)
                        
                    created_at = datetime.now(timezone.utc) - timedelta(days=random_days_ago)
                    
                    new_ticket = Ticket(
                        title=f"Issue with Truck {random.randint(100, 999)}",
                        description=random.choice(descriptions),
                        vehicle_id=f"VEH-{random.randint(10, 99)}",
                        category_id=random.choice(categories).id,
                        creator_id=1,
                        priority=random.choice(priorities),
                        status=random.choice(statuses),
                        created_at=created_at
                    )
                    db.add(new_ticket)
            
            db.commit()
            print("✅ Seeding complete with mock tickets!")

        except Exception as e:
            print(f"❌ Seed failed: {e}")
            db.rollback()

if __name__ == "__main__":
    seed_db()