import re
from typing import Optional
from sqlalchemy.orm import Session
from src.database import SessionLocal
from src.models import (
    Driver,
    DriverPII,
    Vehicle,
    Ticket,
    TicketHistory,
    TicketStatus,
    TicketCategory,
    PriorityLevel,
    Language,
    HistoryEventType,
    Comment,
)
from src.models.attachment import Attachment
from src.schemas.ticket import TicketCreate

DEFAULT_CATEGORY_NAME = "Other"
DEFAULT_PRIORITY_CODE = "MEDIUM"
DEFAULT_STATUS_NAME = "OPEN"
DEFAULT_LANGUAGE_CODE = "eng"
DEFAULT_HISTORY_EVENT_NAME = "TICKET_CREATED"


def get_or_create_driver(chat_id: str, db: Session) -> Driver:
    driver = db.query(Driver).filter(Driver.telegram_chat_id == chat_id).first()
    if driver:
        return driver

    driver = Driver(telegram_chat_id=chat_id)
    db.add(driver)
    db.flush()

    pii = DriverPII(
        driver_id=driver.id,
        full_name=f"Driver #{driver.id}",
        phone_number=""
    )
    db.add(pii)
    db.commit()
    db.refresh(driver)
    return driver


def get_default_vehicle_id(db: Session) -> int:
    vehicle = db.query(Vehicle).filter(Vehicle.is_active.is_(True)).order_by(Vehicle.id.asc()).first()
    if not vehicle:
        vehicle = db.query(Vehicle).order_by(Vehicle.id.asc()).first()
    if not vehicle:
        raise ValueError("No vehicle records found in database")
    return vehicle.id


def get_default_category_id(db: Session) -> int:
    category = db.query(TicketCategory).filter(TicketCategory.name == DEFAULT_CATEGORY_NAME).first()
    if not category:
        category = db.query(TicketCategory).order_by(TicketCategory.id.asc()).first()
    if not category:
        raise ValueError("No ticket category records found in database")
    return category.id


def get_default_priority_id(db: Session) -> int:
    priority = db.query(PriorityLevel).filter(PriorityLevel.code == DEFAULT_PRIORITY_CODE).first()
    if not priority:
        priority = db.query(PriorityLevel).order_by(PriorityLevel.id.asc()).first()
    if not priority:
        raise ValueError("No priority level records found in database")
    return priority.id


def get_default_status_id(db: Session) -> int:
    status = db.query(TicketStatus).filter(TicketStatus.name == DEFAULT_STATUS_NAME).first()
    if not status:
        status = db.query(TicketStatus).order_by(TicketStatus.id.asc()).first()
    if not status:
        raise ValueError("No ticket status records found in database")
    return status.id


def get_language_id(db: Session, text: str) -> int:
    language_code = detect_language_code(text)
    language = db.query(Language).filter(Language.code == language_code).first()
    if not language:
        language = db.query(Language).order_by(Language.id.asc()).first()
    if not language:
        raise ValueError("No language records found in database")
    return language.id


def detect_language_code(text: str) -> str:
    if re.search(r"[\u0400-\u04FF]", text):
        return "rus"
    return DEFAULT_LANGUAGE_CODE


def get_history_event_type_id(db: Session) -> int:
    event_type = db.query(HistoryEventType).filter(HistoryEventType.name == DEFAULT_HISTORY_EVENT_NAME).first()
    if event_type:
        return event_type.id
    event_type = db.query(HistoryEventType).order_by(HistoryEventType.id.asc()).first()
    if not event_type:
        raise ValueError("No history event type records found in database")
    return event_type.id


def get_vehicle_options_text() -> str:
    with SessionLocal() as db:
        vehicles = db.query(Vehicle).order_by(Vehicle.id.asc()).all()
        if not vehicles:
            return "No vehicles available at the moment."
        return "\n".join(
            f"{vehicle.id}. {vehicle.license_plate} ({vehicle.make_model})"
            for vehicle in vehicles
        )


def get_category_options_text() -> str:
    with SessionLocal() as db:
        categories = db.query(TicketCategory).order_by(TicketCategory.id.asc()).all()
        if not categories:
            return "No ticket categories available at the moment."
        return "\n".join(
            f"{category.id}. {category.name}"
            for category in categories
        )


def get_category_buttons() -> list:
    from aiogram.types import KeyboardButton
    with SessionLocal() as db:
        categories = db.query(TicketCategory).order_by(TicketCategory.id.asc()).all()
        if not categories:
            return [[KeyboardButton(text="No categories available")]]
        buttons = []
        for category in categories:
            buttons.append([KeyboardButton(text=category.name)])
        return buttons


def get_vehicle_buttons() -> list:
    from aiogram.types import KeyboardButton
    with SessionLocal() as db:
        vehicles = db.query(Vehicle).filter(Vehicle.is_active.is_(True)).order_by(Vehicle.id.asc()).all()
        if not vehicles:
            return [[KeyboardButton(text="No vehicles available")]]
        buttons = []
        for vehicle in vehicles:
            buttons.append([KeyboardButton(text=vehicle.license_plate)])
        return buttons


def get_ai_lookup_data() -> dict:
    with SessionLocal() as db:
        categories = db.query(TicketCategory).order_by(TicketCategory.id.asc()).all()
        priorities = db.query(PriorityLevel).order_by(PriorityLevel.id.asc()).all()

        return {
            "categories": [
                {"id": category.id, "name": category.name}
                for category in categories
            ],
            "priorities": [
                {"id": priority.id, "name": priority.label}
                for priority in priorities
            ],
        }


def find_vehicle_id(text: str, db: Optional[Session] = None) -> Optional[int]:
    normalized = text.strip()
    if not normalized:
        return None

    def query_vehicle(session: Session) -> Optional[Vehicle]:
        from sqlalchemy import func
        if normalized.isdigit():
            vehicle = session.query(Vehicle).filter(Vehicle.id == int(normalized)).first()
            if vehicle:
                return vehicle
        vehicle = session.query(Vehicle).filter(func.upper(Vehicle.license_plate) == normalized.upper()).first()
        if vehicle:
            return vehicle
        return session.query(Vehicle).filter(func.upper(Vehicle.license_plate).like(f"%{normalized.upper()}%")).first()

    if db is not None:
        vehicle = query_vehicle(db)
    else:
        with SessionLocal() as session:
            vehicle = query_vehicle(session)

    return vehicle.id if vehicle else None
def find_vehicle_by_id(vehicle_id: int, db: Optional[Session] = None) -> Optional[Vehicle]:
    def query(session: Session) -> Optional[Vehicle]:
        return session.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    
    if db is not None:
        return query(db)
    else:
        with SessionLocal() as session:
            return query(session)


def find_category_id(text: str, db: Optional[Session] = None) -> Optional[int]:
    normalized = text.strip()
    if not normalized:
        return None

    def query_category(session: Session) -> Optional[TicketCategory]:
        from sqlalchemy import func
        if normalized.isdigit():
            category = session.query(TicketCategory).filter(TicketCategory.id == int(normalized)).first()
            if category:
                return category
        category = session.query(TicketCategory).filter(func.upper(TicketCategory.name) == normalized.upper()).first()
        if category:
            return category
        return session.query(TicketCategory).filter(func.upper(TicketCategory.name).like(f"%{normalized.upper()}%")).first()

    if db is not None:
        category = query_category(db)
    else:
        with SessionLocal() as session:
            category = query_category(session)

    return category.id if category else None


def create_ticket_for_telegram(
    title: str,
    description: str,
    telegram_chat_id: str,
    vehicle_id: Optional[int] = None,
    ticket_category_id: Optional[int] = None,
    priority_level_id: Optional[int] = None,
    ai_suggestion: Optional[str] = None,
    original_message: Optional[str] = None,
) -> dict:
    if not title or not description:
        raise ValueError("Title and description are required to create a ticket")

    with SessionLocal() as db:
        driver = get_or_create_driver(chat_id=telegram_chat_id, db=db)
        if vehicle_id is None:
            vehicle_id = get_default_vehicle_id(db)
        if ticket_category_id is None:
            ticket_category_id = get_default_category_id(db)

        # TicketCreate Pydantic schema expects ai_suggestion now
        ticket_payload = TicketCreate(
            vehicle_id=vehicle_id,
            driver_id=driver.id,
            ticket_category_id=ticket_category_id,
            priority_level_id=priority_level_id or get_default_priority_id(db),
            status_id=get_default_status_id(db),
            original_message_lang_id=get_language_id(db, description),
            title=title.strip(),
            description=description.strip(),
            original_message=original_message.strip() if original_message else description.strip(),
            ai_suggestion=ai_suggestion,  # Passed seamlessly into schema validation
        )

        new_ticket = Ticket(**ticket_payload.model_dump(), source="TELEGRAM")

        db.add(new_ticket)
        db.flush()
        ticket_id = new_ticket.id

        event_type_id = get_history_event_type_id(db)
        history = TicketHistory(
            ticket_id=ticket_id,
            staff_id=None,
            event_type_id=event_type_id,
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
        
        driver_id_val = driver.id

    return {"ticket_id": ticket_id, "driver_id": driver_id_val}


def add_ticket_attachments(ticket_id: int, driver_id: int, attachments: list[dict]):
    if not attachments:
        return
    with SessionLocal() as db:
        for att in attachments:
            new_att = Attachment(
                ticket_id=ticket_id,
                uploaded_by_driver_id=driver_id,
                s3_object_key=att["s3_object_key"],
                file_name=att["file_name"],
                file_type=att["file_type"]
            )
            db.add(new_att)
        db.commit()


def get_user_tickets(telegram_chat_id: str) -> list:
    """Get all active tickets for a user"""
    with SessionLocal() as db:
        driver = db.query(Driver).filter(Driver.telegram_chat_id == telegram_chat_id).first()
        if not driver:
            return []
        
        tickets = (
            db.query(Ticket, TicketStatus)
            .join(TicketStatus, Ticket.status_id == TicketStatus.id)
            .filter(Ticket.driver_id == driver.id, Ticket.is_active.is_(True))
            .order_by(Ticket.created_at.desc())
            .all()
        )
        
        result = []
        for ticket, status in tickets:
            result.append({
                "id": ticket.id,
                "status": status.name,
                "title": ticket.title or "N/A"
            })
        
        return result


def get_ticket_details(ticket_id: int, telegram_chat_id: str) -> Optional[dict]:
    """Get detailed information about a specific ticket"""
    with SessionLocal() as db:
        driver = db.query(Driver).filter(Driver.telegram_chat_id == telegram_chat_id).first()
        if not driver:
            return None
        
        ticket = (
            db.query(Ticket)
            .filter(Ticket.id == ticket_id, Ticket.driver_id == driver.id)
            .first()
        )
        
        if not ticket:
            return None
            
        comments = (
            db.query(Comment)
            .filter(Comment.ticket_id == ticket_id, Comment.is_active.is_(True))
            .order_by(Comment.created_at.asc())
            .all()
        )
        
        comments_list = []
        for c in comments:
            author_name = "Staff"
            if c.staff:
                author_name = c.staff.full_name or f"Staff #{c.staff.id}"
            
            # Format timestamp with timezone
            if c.created_at:
                tz = c.created_at.tzname() if c.created_at.tzinfo else "UTC"
                if not tz:
                    tz = "UTC"
                time_str = c.created_at.strftime(f"%Y-%m-%d %H:%M {tz}").strip()
            else:
                time_str = "N/A"
                
            comments_list.append({
                "author": author_name,
                "body": c.body,
                "created_at": time_str
            })
        
        # Resolve timezone for resolved_at if timezone-aware
        resolved_time_str = None
        if ticket.resolved_at:
            tz = ticket.resolved_at.tzname() if ticket.resolved_at.tzinfo else "UTC"
            if not tz:
                tz = "UTC"
            resolved_time_str = ticket.resolved_at.strftime(f"%Y-%m-%d %H:%M {tz}").strip()

        return {
            "id": ticket.id,
            "title": ticket.title or "N/A",
            "description": ticket.description or "N/A",
            "status": ticket.status.name if ticket.status else "Unknown",
            "category": ticket.ticket_category.name if ticket.ticket_category else "N/A",
            "vehicle": f"{ticket.vehicle.license_plate} ({ticket.vehicle.make_model})" if ticket.vehicle else "N/A",
            "created_at": ticket.created_at.strftime("%Y-%m-%d %H:%M") if ticket.created_at else "N/A",
            "priority": ticket.priority_level.code if ticket.priority_level else "N/A",
            "ai_suggestion": getattr(ticket, "ai_suggestion", None),  # Direct attribute lookup mapping
            "comments": comments_list,
            "resolution_type": ticket.resolution_type.name if ticket.resolution_type else None,
            "resolution_notes": ticket.resolution_notes,
            "resolved_at": resolved_time_str,
        }


def get_driver_name_or_create(telegram_chat_id: str) -> str:
    """Get the driver's name, or register them dynamically if they don't exist"""
    with SessionLocal() as db:
        driver = get_or_create_driver(telegram_chat_id, db)
        return driver.full_name or f"Driver #{driver.id}"