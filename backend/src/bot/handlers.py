from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from src.bot.ai_service import get_ai_response

router = Router()

# Define FSM States
class TicketForm(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_media = State()

@router.message(Command("start"))
async def cmd_start(message: Message):
    kb = [[KeyboardButton(text="🎫 Create New Ticket")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Hello! I'm your Logistics Assistant.\n\n"
        "Click the button below to report an issue, or just ask me a question!",
        reply_markup=keyboard
    )

@router.message(F.text == "🎫 Create New Ticket")
async def start_creation(message: Message, state: FSMContext):
    await state.set_state(TicketForm.waiting_for_title)
    await message.answer("What's the issue? (Provide a short title)", reply_markup=ReplyKeyboardRemove())

@router.message(TicketForm.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(TicketForm.waiting_for_description)
    await message.answer("Got it. Now please describe the problem in detail:")

@router.message(TicketForm.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(TicketForm.waiting_for_media)
    
    kb = [[KeyboardButton(text="✅ Done (No Media)")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer("Optional: Send photos or a video. Click 'Done' when finished.", reply_markup=keyboard)

# Capture Media (Photo/Video)
@router.message(TicketForm.waiting_for_media, F.photo | F.video)
async def handle_media(message: Message, state: FSMContext):
    data = await state.get_data()
    media_list = data.get("media_ids", [])
    
    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)
    
    await state.update_data(media_ids=media_list)
    await message.answer(f"Attached {len(media_list)} file(s). Send more or click 'Done'.")

@router.message(TicketForm.waiting_for_media, F.text == "✅ Done (No Media)")
async def finalize_ticket(message: Message, state: FSMContext):
    user_data = await state.get_data()
    
    # Debug print - later we will call the API to save this to DB
    print(f"SAVING TICKET: {user_data}")
    
    await state.clear()
    await message.answer("Ticket submitted successfully! 🚛", reply_markup=ReplyKeyboardRemove())

# AI Chat Handler (Only triggers if NOT in a ticket-creation state)
@router.message(F.text)
async def handle_chat(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
        ai_answer = await get_ai_response(message.text)
        await message.answer(ai_answer)