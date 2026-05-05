import asyncio

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)

from src.bot.ai_service import get_ai_response
from src.bot.db_utils import (
    create_ticket_for_telegram,
    find_vehicle_id,
    find_category_id,
    get_vehicle_options_text,
    get_category_options_text,
)

router = Router()


# Define FSM States
class TicketForm(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_vehicle = State()
    waiting_for_category = State()
    waiting_for_media = State()


@router.message(Command("start"))
async def cmd_start(message: Message):
    kb = [[KeyboardButton(text="🎫 Create New Ticket")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Hello! I'm your Logistics Assistant.\n\n"
        "Click the button below to report an issue, or just ask me a question!",
        reply_markup=keyboard,
    )


@router.message(F.text == "🎫 Create New Ticket")
async def start_creation(message: Message, state: FSMContext):
    await state.set_state(TicketForm.waiting_for_title)
    await message.answer(
        "What's the issue? (Provide a short title)", reply_markup=ReplyKeyboardRemove()
    )


@router.message(TicketForm.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(TicketForm.waiting_for_description)
    await message.answer("Got it. Now please describe the problem in detail:")


@router.message(TicketForm.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(TicketForm.waiting_for_vehicle)

    vehicle_options = await asyncio.to_thread(get_vehicle_options_text)
    await message.answer(
        "Which vehicle is affected? Send the vehicle ID or license plate from the list below:\n\n"
        f"{vehicle_options}"
    )


@router.message(TicketForm.waiting_for_vehicle)
async def process_vehicle(message: Message, state: FSMContext):
    vehicle_text = message.text.strip()
    vehicle_id = await asyncio.to_thread(find_vehicle_id, vehicle_text)

    if not vehicle_id:
        vehicle_options = await asyncio.to_thread(get_vehicle_options_text)
        await message.answer(
            "I couldn't match that vehicle. Please send the vehicle ID or plate from this list:\n\n"
            f"{vehicle_options}"
        )
        return

    await state.update_data(vehicle_id=vehicle_id)
    await state.set_state(TicketForm.waiting_for_category)

    category_options = await asyncio.to_thread(get_category_options_text)
    await message.answer(
        "Choose a category for this ticket by typing the category ID or name:\n\n"
        f"{category_options}"
    )


@router.message(TicketForm.waiting_for_category)
async def process_category(message: Message, state: FSMContext):
    category_text = message.text.strip()
    category_id = await asyncio.to_thread(find_category_id, category_text)

    if not category_id:
        category_options = await asyncio.to_thread(get_category_options_text)
        await message.answer(
            "I couldn't match that category. Please send the category ID or name from this list:\n\n"
            f"{category_options}"
        )
        return

    await state.update_data(ticket_category_id=category_id)
    await state.set_state(TicketForm.waiting_for_media)

    kb = [[KeyboardButton(text="✅ Done (No Media)")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Optional: Send photos or a video. Click 'Done' when finished.",
        reply_markup=keyboard,
    )


# Capture Media (Photo/Video)
@router.message(TicketForm.waiting_for_media, F.photo | F.video)
async def handle_media(message: Message, state: FSMContext):
    data = await state.get_data()
    media_list = data.get("media_ids", [])

    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)

    await state.update_data(media_ids=media_list)
    await message.answer(
        f"Attached {len(media_list)} file(s). Send more or click 'Done'."
    )


@router.message(TicketForm.waiting_for_media, F.text == "✅ Done (No Media)")
async def finalize_ticket(message: Message, state: FSMContext):
    user_data = await state.get_data()
    title = user_data.get("title")
    description = user_data.get("description")
    vehicle_id = user_data.get("vehicle_id")
    ticket_category_id = user_data.get("ticket_category_id")

    if not title or not description or not vehicle_id or not ticket_category_id:
        await message.answer(
            "I need a title, description, vehicle, and category to create the ticket. Please try again.",
            reply_markup=ReplyKeyboardRemove(),
        )
        await state.clear()
        return

    try:
        result = await asyncio.to_thread(
            create_ticket_for_telegram,
            title,
            description,
            str(message.chat.id),
            vehicle_id=vehicle_id,
            ticket_category_id=ticket_category_id,
        )
        ticket_id = result.get("ticket_id")
        await message.answer(
            f"Ticket submitted successfully! 🚛\nTicket ID: {ticket_id}",
            reply_markup=ReplyKeyboardRemove(),
        )
    except Exception as exc:
        print(f"Ticket creation failed: {exc}")
        await message.answer(
            "Sorry, I couldn't save your ticket right now. Please try again later.",
            reply_markup=ReplyKeyboardRemove(),
        )
    finally:
        await state.clear()


# AI Chat Handler (Only triggers if NOT in a ticket-creation state)
@router.message(F.text)
async def handle_chat(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
        ai_answer = await get_ai_response(message.text)
        await message.answer(ai_answer)
