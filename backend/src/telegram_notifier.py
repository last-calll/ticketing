import os
from aiogram import Bot
from src.database import SessionLocal
from src.models import Ticket, TicketStatus, ResolutionType

async def notify_driver_status_change(ticket_id: int):
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        print("[Notifier] No TELEGRAM_TOKEN found in environment.")
        return

    # Use a fresh database session to query
    with SessionLocal() as db:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket or not ticket.driver:
            print(f"[Notifier] Ticket {ticket_id} or driver not found.")
            return

        chat_id = ticket.driver.telegram_chat_id
        if not chat_id:
            print(f"[Notifier] Driver for ticket {ticket_id} has no telegram_chat_id.")
            return

        status_name = ticket.status.name if ticket.status else "Unknown"
        status_upper = status_name.upper()
        ticket_title = ticket.title or "Untitled"
        
        if status_upper == "RESOLVED":
            message_text = f"Your issue <b>\"{ticket_title}\"</b> has been resolved!\n"
            if ticket.resolution_type:
                message_text += f"\n<b>Resolution Type:</b> {ticket.resolution_type.name}"
            if ticket.resolved_at:
                tz = ticket.resolved_at.tzname() if ticket.resolved_at.tzinfo else "UTC"
                if not tz:
                    tz = "UTC"
                resolved_time_str = ticket.resolved_at.strftime(f"%Y-%m-%d %H:%M {tz}").strip()
                message_text += f"\n<b>Resolved at:</b> {resolved_time_str}"
            if ticket.resolution_notes:
                message_text += f"\n<b>Notes:</b> <i>{ticket.resolution_notes}</i>"
        else:
            message_text = f"Your issue <b>\"{ticket_title}\"</b> status changed to: <b>{status_name}</b>"

    try:
        async with Bot(token=token) as bot:
            await bot.send_message(chat_id=chat_id, text=message_text, parse_mode="HTML")
            print(f"[Notifier] Notification successfully sent to driver for ticket {ticket.id}.")
    except Exception as e:
        print(f"[Notifier] Failed to send Telegram notification: {e}")
