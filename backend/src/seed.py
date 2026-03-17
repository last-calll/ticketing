from src.database import SessionLocal, engine
from src.models import Base, User, Category, PriorityLevel
from src.models.types import UserRole


def seed_db():
    Base.metadata.create_all(bind=engine)

    # 'with' handles closing the session automatically
    with SessionLocal() as db:
        try:
            # 0. Seed Priority Levels
            if db.query(PriorityLevel).count() == 0:
                priorities = [
                    PriorityLevel(code="LOW", label="Low", sort_order=10),
                    PriorityLevel(code="MEDIUM", label="Medium", sort_order=20),
                    PriorityLevel(code="HIGH", label="High", sort_order=30),
                    PriorityLevel(code="URGENT", label="Urgent", sort_order=40),
                ]
                db.add_all(priorities)

            # 1. Seed Categories
            if db.query(Category).count() == 0:
                categories = [
                    Category(name="Technical", description="Mechanical issues", default_priority="HIGH"),
                    Category(name="Customs", description="Paperwork", default_priority="MEDIUM"),
                    Category(name="Route Change", description="Pathing issues", default_priority="LOW")
                ]
                db.add_all(categories)
                #print(" Categories added.")

            # 2. Seed Admin User
            if not db.query(User).filter_by(id=1).first():
                admin = User(
                    id=1,
                    email="admin@test.com",
                    hashed_password="123",
                    role=UserRole.ADMIN
                )
                db.add(admin)
                #print(" Admin user added.")

            db.commit()
            #print(" Seeding complete.")

        except Exception as e:
            print(f" Seed failed: {e}")
            db.rollback()


if __name__ == "__main__":
    seed_db()