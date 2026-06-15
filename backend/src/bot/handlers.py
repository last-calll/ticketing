import asyncio
import io
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from src.bot.ai_service import AIService
from src.bot.db_utils import (
    create_ticket_for_telegram,
    find_vehicle_id,
    find_category_id,
    get_category_buttons,
    get_vehicle_buttons,
    get_user_tickets,
    get_ticket_details,
    get_ai_lookup_data,
    add_ticket_attachments,
    get_driver_name_or_create,
)
from src.s3_utils import upload_file_to_s3

router = Router()

async def _process_ticket_media(bot, ticket_id: int, driver_id: int, media_ids: list):
    if not media_ids:
        return
    attachments = []
    for file_id in media_ids:
        file = await bot.get_file(file_id)
        file_io = io.BytesIO()
        await bot.download_file(file.file_path, file_io)
        file_bytes = file_io.getvalue()
        
        content_type = "image/jpeg" if file.file_path.endswith((".jpg", ".jpeg")) else "video/mp4" if file.file_path.endswith(".mp4") else "application/octet-stream"
        original_name = file.file_path.split("/")[-1] if file.file_path else "telegram_upload"
        
        s3_key = await upload_file_to_s3(file_bytes, original_name, content_type)
        attachments.append({
            "s3_object_key": s3_key,
            "file_name": original_name,
            "file_type": content_type
        })
    
    await asyncio.to_thread(add_ticket_attachments, ticket_id, driver_id, attachments)


def build_main_menu(ai_mode: bool = False) -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="✏️ Report Issue")],
        [KeyboardButton(text="🔍 Check Status")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


async def clear_state_preserving_ai_mode(state: FSMContext):
    await state.clear()


# Define FSM States
class TicketForm(StatesGroup):
    waiting_for_mode = State()
    waiting_for_ai_desc_mode = State()
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_vehicle = State()
    waiting_for_category = State()
    waiting_for_ai_description = State()
    waiting_for_ai_preview_confirmation = State()
    waiting_for_ai_edit_category = State()
    waiting_for_ai_edit_title = State()
    waiting_for_ai_edit_description = State()
    waiting_for_media = State()
    waiting_for_ai_media = State()
    viewing_tickets = State()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    keyboard = build_main_menu()
    driver_name = await asyncio.to_thread(get_driver_name_or_create, str(message.chat.id))
    await message.answer(
        f"Hello, {driver_name}! I'm your Logistics Assistant.\n\n"
        f"Please note that this is just a demo, and your name is <b>{driver_name}</b>.\n\n"
        "Click the button below to report an issue or check its status.",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


@router.message(F.text == "❌ Cancel", StateFilter(
    TicketForm.waiting_for_mode,
    TicketForm.waiting_for_ai_desc_mode,
    TicketForm.waiting_for_vehicle,
    TicketForm.waiting_for_category,
    TicketForm.waiting_for_title,
    TicketForm.waiting_for_description,
    TicketForm.waiting_for_ai_description,
    TicketForm.waiting_for_ai_preview_confirmation,
    TicketForm.waiting_for_ai_edit_category,
    TicketForm.waiting_for_ai_edit_title,
    TicketForm.waiting_for_ai_edit_description,
    TicketForm.waiting_for_media,
    TicketForm.waiting_for_ai_media,
))
async def cancel_ticket(message: Message, state: FSMContext):
    await state.clear()
    keyboard = build_main_menu()
    await message.answer(
        "Issue reporting cancelled.",
        reply_markup=keyboard,
    )


@router.message(F.text == "✏️ Report Issue", StateFilter("*"))
async def start_creation(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(TicketForm.waiting_for_mode)
    kb = [
        [KeyboardButton(text="🎤 Speak/Type (AI)"), KeyboardButton(text="📋 Fill Form (Manual)")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "How would you like to report your issue?\n\n"
        "🎤 <b>Speak/Type (AI)</b>: Send a voice note or type your issue in a single message, and the AI will fill out the details.\n\n"
        "📋 <b>Fill Form (Manual)</b>: Type the details yourself step-by-step.",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


@router.message(TicketForm.waiting_for_mode, F.text.in_(["🎤 Speak/Type (AI)", "📋 Fill Form (Manual)"]))
async def process_mode(message: Message, state: FSMContext):
    ai_mode = (message.text == "🎤 Speak/Type (AI)")
    await state.update_data(ai_mode=ai_mode)
    await state.set_state(TicketForm.waiting_for_vehicle)
    
    vehicle_buttons = await asyncio.to_thread(get_vehicle_buttons)
    kb = list(vehicle_buttons)
    kb.append([KeyboardButton(text="❌ Cancel")])
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Which vehicle is affected? Please select from the list or enter the license plate:",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_title, F.text)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(TicketForm.waiting_for_description)
    await message.answer("Got it. Now please describe the problem in detail:")


@router.message(TicketForm.waiting_for_description, F.text)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(TicketForm.waiting_for_media)

    kb = [
        [KeyboardButton(text="⏭️ Skip Photos/Videos")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Got it. Optional: send photos or videos. Click 'Skip Photos/Videos' when finished.",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_description, F.voice)
async def reject_manual_voice_description(message: Message, state: FSMContext):
    await message.answer(
        "Voice messages are only supported in Speak/Type (AI) Mode. "
        "Please type your description or cancel and report the issue using Speak/Type (AI) Mode."
    )


@router.message(TicketForm.waiting_for_vehicle, F.text)
async def process_vehicle(message: Message, state: FSMContext):
    vehicle_text = message.text.strip()
    vehicle_id = await asyncio.to_thread(find_vehicle_id, vehicle_text)

    if not vehicle_id:
        vehicle_buttons = await asyncio.to_thread(get_vehicle_buttons)
        kb = list(vehicle_buttons)
        kb.append([KeyboardButton(text="❌ Cancel")])
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "I couldn't match that vehicle. Please select from the options or enter a valid license plate:",
            reply_markup=keyboard,
        )
        return

    await state.update_data(vehicle_id=vehicle_id)
    current_data = await state.get_data()
    ai_mode = current_data.get("ai_mode", False)
    print(f"[AI FLOW] process_vehicle vehicle_id={vehicle_id} ai_mode={ai_mode} state={await state.get_state()}")

    if ai_mode:
        await state.set_state(TicketForm.waiting_for_ai_desc_mode)
        kb = [
            [KeyboardButton(text="🎤 Speak (Voice)"), KeyboardButton(text="✍️ Type (Text)")],
            [KeyboardButton(text="❌ Cancel")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "How would you like to describe your issue?\n\n"
            "🎤 <b>Speak (Voice)</b>: Send a voice message explaining the problem.\n"
            "✍️ <b>Type (Text)</b>: Type your description manually.",
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        return

    await state.set_state(TicketForm.waiting_for_category)
    category_buttons = await asyncio.to_thread(get_category_buttons)
    kb = list(category_buttons)
    kb.append([KeyboardButton(text="❌ Cancel")])
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Choose a category for this issue:",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_ai_desc_mode, F.text.in_(["🎤 Speak (Voice)", "✍️ Type (Text)"]))
async def process_ai_desc_mode(message: Message, state: FSMContext):
    desc_type = "voice" if message.text == "🎤 Speak (Voice)" else "text"
    await state.update_data(desc_type=desc_type)
    await state.set_state(TicketForm.waiting_for_ai_description)
    
    if desc_type == "voice":
        kb = [
            [KeyboardButton(text="✍️ Switch to Typing")],
            [KeyboardButton(text="❌ Cancel")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "Please record and send a voice message describing the issue.\n"
            "Hold the microphone button on your screen and talk.\n\n"
            "<i>Example: 'The front left tire is flat on my truck, it's urgent!'</i>",
            reply_markup=keyboard,
            parse_mode="HTML",
        )
    else:
        kb = [
            [KeyboardButton(text="🎤 Switch to Speaking")],
            [KeyboardButton(text="❌ Cancel")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "Please type your issue description in a single message.\n\n"
            "<i>Example: 'The front left tire is flat on my truck, it's urgent!'</i>",
            reply_markup=keyboard,
            parse_mode="HTML",
        )


@router.message(TicketForm.waiting_for_category, F.text)
async def process_category(message: Message, state: FSMContext):
    category_text = message.text.strip()
    category_id = await asyncio.to_thread(find_category_id, category_text)

    if not category_id:
        category_buttons = await asyncio.to_thread(get_category_buttons)
        kb = list(category_buttons)
        kb.append([KeyboardButton(text="❌ Cancel")])
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "I couldn't match that category. Please select from the options:",
            reply_markup=keyboard,
        )
        return

    await state.update_data(ticket_category_id=category_id, ticket_category_name=category_text)
    await state.set_state(TicketForm.waiting_for_description)
    await message.answer(
        "Great. Now please describe the problem in detail:",
        reply_markup=ReplyKeyboardRemove(),
    )


# --- AI MODE ONLY EXTRACTION FLOW ---
async def _analyze_and_preview_ai_description(message: Message, state: FSMContext, issue_text: str):
    data = await state.get_data()
    vehicle_id = data.get("vehicle_id")
    print(f"[AI FLOW] _analyze_and_preview_ai_description state={await state.get_state()} data={{'vehicle_id': vehicle_id, 'ai_mode': data.get('ai_mode')}}")
    if not vehicle_id:
        await message.answer(
            "I lost the selected vehicle. Please start again by reporting a new issue."
        )
        await clear_state_preserving_ai_mode(state)
        return

    lookup_data = await asyncio.to_thread(get_ai_lookup_data)
    ai_service = AIService()
    try:
        print(f"[AI] Analyzing description with model={ai_service.classify_model}")
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
        extraction = await ai_service.analyze_description(issue_text, lookup_data)
        print(f"[AI] Extraction result: {extraction}")
    except Exception as exc:
        import traceback
        print(f"[AI] extraction failed: {exc}")
        traceback.print_exc()
        await message.answer(
            "I couldn't analyze your description with AI right now. Please try describing your issue again (you can type or send another voice message)."
        )
        return

    ticket_category_id = extraction.get("ticket_category_id")
    priority_level_id = extraction.get("priority_level_id")
    title = extraction.get("title")
    ai_description = extraction.get("description")
    ai_suggestion = extraction.get("ai_suggestion", "")

    if not ticket_category_id or not priority_level_id or not title or not ai_description:
        await message.answer(
            "The AI couldn't extract all required fields from your description. Please try describing your issue again with more details (you can type or send another voice message)."
        )
        return

    # Store AI extraction and the RAG advisory text in state explicitly
    await state.update_data(
        ai_extracted_title=title,
        ai_extracted_category_id=ticket_category_id,
        ai_extracted_priority_id=priority_level_id,
        ai_extracted_description=ai_description,
        original_message=issue_text,
        ai_suggestion=ai_suggestion
    )

    # Get category name for display
    category_name = "Unknown"
    for cat in lookup_data.get("categories", []):
        if cat.get("id") == ticket_category_id:
            category_name = cat.get("name", "Unknown")
            break

    # Get priority name for display
    priority_name = "Unknown"
    for pri in lookup_data.get("priorities", []):
        if pri.get("id") == priority_level_id:
            priority_name = pri.get("name", "Unknown")
            break

    # Show preview of AI extraction, along with the RAG guidance plan
    preview_text = (
        "<b>AI Preview</b>\n\n"
        f"<b>Title:</b> {title}\n"
        f"<b>Description:</b> {ai_description}\n"
        f"<b>Category:</b> {category_name}\n"
        f"<b>Priority:</b> {priority_name}\n\n"
    )
    
    if ai_suggestion:
        preview_text += f"<b>Immediate SOP Instructions:</b>\n<i>{ai_suggestion}</i>\n\n"
        
    preview_text += "Does this look correct?"
    
    kb = [
        [KeyboardButton(text="✅ Confirm")],
        [KeyboardButton(text="✏️ Edit Info")],
        [KeyboardButton(text="❌ Cancel")],
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await state.set_state(TicketForm.waiting_for_ai_preview_confirmation)
    await message.answer(preview_text, reply_markup=keyboard, parse_mode="HTML")


@router.message(TicketForm.waiting_for_ai_description, F.text)
async def process_ai_description(message: Message, state: FSMContext):
    issue_text = message.text.strip()
    if issue_text == "✍️ Switch to Typing":
        await state.update_data(desc_type="text")
        kb = [
            [KeyboardButton(text="🎤 Switch to Speaking")],
            [KeyboardButton(text="❌ Cancel")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "Switched to typing mode.\n\n"
            "Please type your issue description in a single message.",
            reply_markup=keyboard,
        )
        return
        
    if issue_text == "🎤 Switch to Speaking":
        await state.update_data(desc_type="voice")
        kb = [
            [KeyboardButton(text="✍️ Switch to Typing")],
            [KeyboardButton(text="❌ Cancel")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "Switched to speaking mode.\n\n"
            "Please hold the microphone button and record a voice message describing the issue.",
            reply_markup=keyboard,
        )
        return

    if not issue_text:
        await message.answer(
            "Please describe your issue in one message so I can extract the right category, priority, and title."
        )
        return
    await _analyze_and_preview_ai_description(message, state, issue_text)


@router.message(TicketForm.waiting_for_ai_description, F.voice)
async def process_ai_voice_description(message: Message, state: FSMContext):
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    await message.answer("Processing your voice message, please wait...")
    
    voice = message.voice
    file_id = voice.file_id
    
    # Generate keyboard for errors and switching
    kb = [
        [KeyboardButton(text="✍️ Switch to Typing")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

    try:
        file = await message.bot.get_file(file_id)
        file_io = io.BytesIO()
        await message.bot.download_file(file.file_path, file_io)
        voice_bytes = file_io.getvalue()
    except Exception as exc:
        print(f"[AI Voice] Failed to download voice message: {exc}")
        await message.answer(
            "Failed to download your voice message. Please try speaking clearly, resending the voice message, or click '✍️ Switch to Typing' below to type instead.",
            reply_markup=keyboard
        )
        return
    
    # 1. Transcribe
    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
        from src.bot.gladia_service import transcribe_audio_bytes
        transcript = await transcribe_audio_bytes(voice_bytes)
        print(f"[AI Voice] Transcribed: {transcript}")
    except Exception as exc:
        import traceback
        print(f"[AI Voice] Transcription failed: {exc}")
        traceback.print_exc()
        await message.answer(
            "Sorry, I couldn't transcribe your voice message. Please try speaking clearly, resending the voice message, or click '✍️ Switch to Typing' below to type instead.",
            reply_markup=keyboard
        )
        return
        
    if not transcript:
        await message.answer(
            "I couldn't hear any text in that voice message. Please try speaking clearly, resending the voice message, or click '✍️ Switch to Typing' below to type instead.",
            reply_markup=keyboard
        )
        return
        
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    await message.answer(f"<b>Here is what I heard:</b>\n<i>{transcript}</i>", parse_mode="HTML")
    
    # 2. Upload voice file to S3 as attachment
    original_name = file.file_path.split("/")[-1] if file.file_path else f"voice_{file_id}.ogg"
    if not original_name.endswith(".ogg"):
        original_name += ".ogg"
    content_type = "audio/ogg"
    
    try:
        s3_key = await upload_file_to_s3(voice_bytes, original_name, content_type)
        await state.update_data(voice_attachment={
            "s3_object_key": s3_key,
            "file_name": original_name,
            "file_type": content_type
        })
    except Exception as exc:
        print(f"[AI Voice] S3 upload failed: {exc}")
        
    # 3. Analyze transcription with AI
    await _analyze_and_preview_ai_description(message, state, transcript)


@router.message(TicketForm.waiting_for_ai_preview_confirmation, F.text == "✅ Confirm")
async def confirm_ai_ticket(message: Message, state: FSMContext):
    """User confirmed the AI extraction - proceed to media upload"""
    data = await state.get_data()
    
    title = data.get("ai_extracted_title")
    description = data.get("ai_extracted_description")
    vehicle_id = data.get("vehicle_id")
    category_id = data.get("ai_extracted_category_id")
    priority_id = data.get("ai_extracted_priority_id")
    
    if not all([title, description, vehicle_id, category_id, priority_id]):
        await message.answer("Missing required information. Please start over.")
        await clear_state_preserving_ai_mode(state)
        return
    
    # Move to media upload state
    await state.set_state(TicketForm.waiting_for_ai_media)
    
    kb = [
        [KeyboardButton(text="⏭️ Skip Photos/Videos")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await message.answer(
        "Extraction confirmed!\n\n"
        "Attach any photos/videos or click 'Skip Photos/Videos' to finish.",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_ai_preview_confirmation, F.text == "✏️ Edit Info")
async def edit_ai_ticket(message: Message, state: FSMContext):
    """User wants to edit the AI extraction - switch to manual flow modification"""
    await state.set_state(TicketForm.waiting_for_ai_edit_category)
    
    category_buttons = await asyncio.to_thread(get_category_buttons)
    kb = [[KeyboardButton(text="Keep Current Category")]] + category_buttons
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await message.answer(
        "Current category selected. Choose a different one or keep it:",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_ai_edit_category, F.text)
async def edit_ai_category(message: Message, state: FSMContext):
    """Handle category edit in AI flow"""
    category_text = message.text.strip()
    if category_text != "Keep Current Category":
        category_id = await asyncio.to_thread(find_category_id, category_text)

        if not category_id:
            category_buttons = await asyncio.to_thread(get_category_buttons)
            kb = [[KeyboardButton(text="Keep Current Category")]] + category_buttons
            keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
            await message.answer(
                "I couldn't match that category. Please select from the options:",
                reply_markup=keyboard,
            )
            return

        await state.update_data(ai_extracted_category_id=category_id)
        
    await state.set_state(TicketForm.waiting_for_ai_edit_title)
    await message.answer(
        "Now edit the title (or press 'Keep Current Title' to keep the AI-generated one):",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Keep Current Title")]], resize_keyboard=True),
    )


@router.message(TicketForm.waiting_for_ai_edit_title, F.text)
async def edit_ai_title(message: Message, state: FSMContext):
    """Handle title edit in AI flow"""
    if message.text != "Keep Current Title":
        await state.update_data(ai_extracted_title=message.text.strip())
    
    await state.set_state(TicketForm.waiting_for_ai_edit_description)
    await message.answer(
        "Now edit the description (or press 'Keep Current Description' to keep the original):",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Keep Current Description")]], resize_keyboard=True),
    )


@router.message(TicketForm.waiting_for_ai_edit_description, F.text)
async def edit_ai_description(message: Message, state: FSMContext):
    """Handle description edit in AI flow"""
    if message.text != "Keep Current Description":
        await state.update_data(ai_extracted_description=message.text.strip())
    
    # Now show the preview again with edited data
    data = await state.get_data()
    
    title = data.get("ai_extracted_title")
    category_id = data.get("ai_extracted_category_id")
    priority_id = data.get("ai_extracted_priority_id")
    ai_suggestion = data.get("ai_suggestion", "")
    
    lookup_data = await asyncio.to_thread(get_ai_lookup_data)
    
    category_name = "Unknown"
    for cat in lookup_data.get("categories", []):
        if cat.get("id") == category_id:
            category_name = cat.get("name", "Unknown")
            break

    priority_name = "Unknown"
    for pri in lookup_data.get("priorities", []):
        if pri.get("id") == priority_id:
            priority_name = pri.get("name", "Unknown")
            break
    
    # Show updated preview
    preview_text = (
        "<b>AI Preview (Edited)</b>\n\n"
        f"<b>Title:</b> {title}\n"
        f"<b>Description:</b> {data.get('ai_extracted_description')}\n"
        f"<b>Category:</b> {category_name}\n"
        f"<b>Priority:</b> {priority_name}\n\n"
    )
    if ai_suggestion:
        preview_text += f"<b>Immediate SOP Instructions:</b>\n<i>{ai_suggestion}</i>\n\n"
        
    preview_text += "Ready to send?"
    
    kb = [
        [KeyboardButton(text="✅ Confirm")],
        [KeyboardButton(text="✏️ Edit Info")],
        [KeyboardButton(text="❌ Cancel")],
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await state.set_state(TicketForm.waiting_for_ai_preview_confirmation)
    await message.answer(preview_text, reply_markup=keyboard, parse_mode="HTML")


@router.message(TicketForm.waiting_for_ai_preview_confirmation, F.text == "❌ Cancel")
async def cancel_ai_ticket(message: Message, state: FSMContext):
    """User cancelled the ticket creation"""
    await state.clear()
    keyboard = build_main_menu()
    await message.answer(
        "Issue reporting cancelled.",
        reply_markup=keyboard,
    )


# Capture Media for AI Flow (Photo/Video)
@router.message(TicketForm.waiting_for_ai_media, F.photo | F.video)
async def handle_ai_media(message: Message, state: FSMContext):
    """Handle media upload in AI flow"""
    data = await state.get_data()
    media_list = data.get("media_ids", [])

    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)

    await state.update_data(media_ids=media_list)
    
    kb = [
        [KeyboardButton(text="✅ Finish Photos/Videos")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        f"Attached {len(media_list)} file(s). Send more or click 'Finish Photos/Videos'.",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_ai_media, F.text.in_(["⏭️ Skip Photos/Videos", "✅ Finish Photos/Videos"]))
async def finalize_ai_ticket(message: Message, state: FSMContext):
    """Finalize AI ticket and return to main menu"""
    user_data = await state.get_data()
    
    title = user_data.get("ai_extracted_title")
    description = user_data.get("ai_extracted_description")
    original_message = user_data.get("original_message")
    vehicle_id = user_data.get("vehicle_id")
    category_id = user_data.get("ai_extracted_category_id")
    priority_id = user_data.get("ai_extracted_priority_id")
    ai_suggestion = user_data.get("ai_suggestion")  # Correctly pulled via the unified key
    
    try:
        # Pass ai_suggestion directly to create_ticket_for_telegram parameters
        result = await asyncio.to_thread(
            create_ticket_for_telegram,
            title,
            description,
            str(message.chat.id),
            vehicle_id=vehicle_id,
            ticket_category_id=int(category_id),
            priority_level_id=int(priority_id),
            ai_suggestion=ai_suggestion,  # Unified DB entry point parameter mapping
            original_message=original_message
        )
        ticket_id = result.get("ticket_id")
        driver_id = result.get("driver_id")
        media_ids = user_data.get("media_ids", [])
        
        if media_ids:
            await message.answer("Uploading your photos/videos, please wait...")
            await _process_ticket_media(message.bot, ticket_id, driver_id, media_ids)

        voice_attachment = user_data.get("voice_attachment")
        if voice_attachment:
            await asyncio.to_thread(
                add_ticket_attachments,
                ticket_id,
                driver_id,
                [voice_attachment]
            )

        success_response = f'Issue "{title}" reported successfully!'
        if ai_suggestion:
            success_response += f"\n\n<b>Reminder SOP Action Plan:</b>\n{ai_suggestion}"

        await message.answer(
            success_response,
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="HTML"
        )
    except Exception as exc:
        print(f"Ticket creation failed: {exc}")
        await message.answer(
            "Sorry, I couldn't save your issue right now. Please try again later.",
            reply_markup=ReplyKeyboardRemove(),
        )
    finally:
        keyboard = build_main_menu()
        await message.answer(
            "What would you like to do next?",
            reply_markup=keyboard,
        )
        await state.clear()


# --- REGULAR USUAL MODE FLOW ---
@router.message(TicketForm.waiting_for_media, F.photo | F.video)
async def handle_media(message: Message, state: FSMContext):
    """Handle media upload in regular flow"""
    data = await state.get_data()
    media_list = data.get("media_ids", [])

    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)

    await state.update_data(media_ids=media_list)
    
    kb = [
        [KeyboardButton(text="✅ Finish Photos/Videos")],
        [KeyboardButton(text="❌ Cancel")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        f"Attached {len(media_list)} file(s). Send more or click 'Finish Photos/Videos'.",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_media, F.text.in_(["⏭️ Skip Photos/Videos", "✅ Finish Photos/Videos"]))
async def finalize_ticket(message: Message, state: FSMContext):
    user_data = await state.get_data()
    description = user_data.get("description")
    vehicle_id = user_data.get("vehicle_id")
    ticket_category_id = user_data.get("ticket_category_id")
    ticket_category_name = user_data.get("ticket_category_name", "General")

    if not description or not vehicle_id or not ticket_category_id:
        await message.answer(
            "I need a description, vehicle, and category to report the issue. Please try again.",
            reply_markup=ReplyKeyboardRemove(),
        )
        await clear_state_preserving_ai_mode(state)
        return

    try:
        # Auto-generate title
        from src.bot.db_utils import find_vehicle_by_id
        vehicle_obj = await asyncio.to_thread(find_vehicle_by_id, vehicle_id)
        license_plate = vehicle_obj.license_plate if vehicle_obj else f"Vehicle {vehicle_id}"
        auto_title = f"{license_plate} - {ticket_category_name}"



        result = await asyncio.to_thread(
            create_ticket_for_telegram,
            auto_title,
            description,
            str(message.chat.id),
            vehicle_id=vehicle_id,
            ticket_category_id=ticket_category_id,
            ai_suggestion=None  # Standard tickets don't include RAG logic
        )
        ticket_id = result.get("ticket_id")
        driver_id = result.get("driver_id")
        media_ids = user_data.get("media_ids", [])
        
        if media_ids:
            await message.answer("Uploading your photos/videos, please wait...")
            await _process_ticket_media(message.bot, ticket_id, driver_id, media_ids)

        await message.answer(
            f'Issue "{auto_title}" reported successfully!',
            reply_markup=ReplyKeyboardRemove(),
        )
        
        await message.answer(
            "What would you like to do next?",
            reply_markup=build_main_menu(),
        )
    except Exception as exc:
        print(f"Ticket creation failed: {exc}")
        await message.answer(
            "Sorry, I couldn't save your issue right now. Please try again later.",
            reply_markup=ReplyKeyboardRemove(),
        )
    finally:
        await state.clear()


# --- GENERAL INTERFACE SYSTEM ---
@router.message(F.text == "🔍 Check Status", StateFilter("*"))
async def start_status_check(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(TicketForm.viewing_tickets)
    chat_id = str(message.chat.id)
    
    user_tickets = await asyncio.to_thread(get_user_tickets, chat_id)
    
    if not user_tickets:
        await message.answer(
            "You don't have any issues yet. Create one by clicking '✏️ Report Issue'."
        )
        await state.clear()
        return
    
    kb = []
    ticket_lookup = {}
    
    status_emoji = {
        "CREATED": "🟢",
        "PENDING INFO": "🟡",
        "IN PROGRESS": "🔵",
        "BLOCKED": "🔴",
        "IN REVIEW": "🟣",
        "RESOLVED": "✅"
    }
    
    for ticket in user_tickets:
        status_upper = ticket['status'].upper()
        emoji = status_emoji.get(status_upper, "⚪")
        button_text = f"{emoji} {ticket['title']} ({ticket['status']})"
        ticket_lookup[button_text] = ticket['id']
        kb.append([KeyboardButton(text=button_text)])
    kb.append([KeyboardButton(text="🔙 Back")])

    await state.update_data(ticket_lookup=ticket_lookup)
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Select an issue to view details:",
        reply_markup=keyboard,
    )


@router.message(TicketForm.viewing_tickets)
async def show_ticket_details(message: Message, state: FSMContext):
    try:
        ticket_text = message.text
        data = await state.get_data()
        ticket_lookup = data.get("ticket_lookup", {})
        ticket_id = ticket_lookup.get(ticket_text)

        if not ticket_id:
            if message.text == "🔙 Back":
                return await back_to_main(message, state)
            await message.answer("I couldn't find that issue. Please choose one from the list.")
            return

        chat_id = str(message.chat.id)
        ticket_details = await asyncio.to_thread(get_ticket_details, ticket_id, chat_id)

        if not ticket_details:
            await message.answer("Issue not found or access denied.")
            return

        details_text = format_ticket_details(ticket_details)
        await message.answer(details_text, parse_mode="HTML")

        kb = [
            [KeyboardButton(text="🔙 Back")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        await message.answer(
            "You can go back to the main menu:",
            reply_markup=keyboard,
        )
    except Exception as e:
        print(f"Error showing ticket details: {e}")
        await message.answer("Error retrieving issue details.")


@router.message(TicketForm.viewing_tickets, F.text.in_(["🔙 Back"]))
async def back_to_main(message: Message, state: FSMContext):
    keyboard = build_main_menu()
    await message.answer(
        "Main menu",
        reply_markup=keyboard,
    )
    await state.clear()


def format_ticket_details(ticket: dict) -> str:
    """Format ticket details for display including AI instructions if populated"""
    status_emoji = {
        "CREATED": "🟢",
        "PENDING INFO": "🟡",
        "IN PROGRESS": "🔵",
        "BLOCKED": "🔴",
        "IN REVIEW": "🟣",
        "RESOLVED": "✅"
    }
    status_upper = ticket.get("status", "CREATED").upper()
    emoji = status_emoji.get(status_upper, "⚪")
    
    if status_upper == "RESOLVED":
        text_blob = (
            f"<b>Title:</b> {ticket.get('title', 'N/A')}\n"
            f"{emoji} <b>Status:</b> {ticket.get('status', 'Unknown')}\n"
            f"<b>Category:</b> {ticket.get('category', 'N/A')}\n"
            f"<b>Vehicle:</b> {ticket.get('vehicle', 'N/A')}\n"
            f"<b>Created at:</b> {ticket.get('created_at', 'N/A')}\n\n"
            "<b>Resolution Details:</b>\n"
        )
        if ticket.get("resolution_type"):
            text_blob += f"<b>Resolution Type:</b> {ticket['resolution_type']}\n"
        if ticket.get("resolved_at"):
            text_blob += f"<b>Resolved at:</b> {ticket['resolved_at']}\n"
        if ticket.get("resolution_notes"):
            text_blob += f"<b>Notes:</b> {ticket['resolution_notes']}\n"
        return text_blob

    text_blob = (
        f"{emoji} <b>Status:</b> {ticket.get('status', 'Unknown')}\n"
        f"<b>Category:</b> {ticket.get('category', 'N/A')}\n"
        f"<b>Vehicle:</b> {ticket.get('vehicle', 'N/A')}\n"
        f"<b>Title:</b> {ticket.get('title', 'N/A')}\n"
        f"<b>Description:</b> {ticket.get('description', 'N/A')}\n"
        f"<b>Created at:</b> {ticket.get('created_at', 'N/A')}\n"
    )
    
    # Updated text layout extraction targeting unified property key
    if ticket.get("ai_suggestion"):
        text_blob += f"\n<b>AI SOP Solution Plan:</b>\n<i>{ticket['ai_suggestion']}</i>\n"
        
    comments = ticket.get("comments", [])
    if comments:
        text_blob += "\n<b>Comments / Updates:</b>\n"
        for comment in comments:
            text_blob += f"<b>{comment['author']}</b> ({comment['created_at']}): <i>{comment['body']}</i>\n\n"
            
    if ticket.get("resolution_type") or ticket.get("resolution_notes"):
        text_blob += "\n<b>Resolution Details:</b>\n"
        if ticket.get("resolution_type"):
            text_blob += f"<b>Resolution Type:</b> {ticket['resolution_type']}\n"
        if ticket.get("resolved_at"):
            text_blob += f"<b>Resolved at:</b> {ticket['resolved_at']}\n"
        if ticket.get("resolution_notes"):
            text_blob += f"<b>Notes:</b> {ticket['resolution_notes']}\n"

    return text_blob


# Fallback Handler (Only triggers if NOT in a ticket-creation state)
@router.message(StateFilter(None), F.text, ~F.text.in_(["✏️ Report Issue", "🔍 Check Status"]))
async def handle_chat(message: Message, state: FSMContext):
    if message.text.startswith("/"):
        return

    await message.answer("I didn't quite get that. Let's create a new issue report instead.")
    await start_creation(message, state)