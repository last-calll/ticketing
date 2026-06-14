import asyncio
import io
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from src.bot.ai_service import AIService, get_ai_response
from src.bot.db_utils import (
    create_ticket_for_telegram,
    find_vehicle_id,
    find_category_id,
    get_category_buttons,
    get_user_tickets,
    get_ticket_details,
    get_ai_lookup_data,
    add_ticket_attachments,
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
        [KeyboardButton(text="🎫 Create New Ticket")],
        [KeyboardButton(text="📋 Check Ticket Status")],
    ]
    # Dynamic button text based on current mode
    if ai_mode:
        kb.append([KeyboardButton(text="🎫 Switch to Usual Mode")])
    else:
        kb.append([KeyboardButton(text="🤖 Switch to AI Mode")])
    
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


async def clear_state_preserving_ai_mode(state: FSMContext):
    data = await state.get_data()
    ai_mode = data.get("ai_mode", False)
    await state.clear()
    if ai_mode:
        await state.update_data(ai_mode=True)


# Define FSM States
class TicketForm(StatesGroup):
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
    await clear_state_preserving_ai_mode(state)
    data = await state.get_data()
    ai_mode = data.get("ai_mode", False)
    keyboard = build_main_menu(ai_mode)
    await message.answer(
        "Hello! I'm your Logistics Assistant.\n\n"
        "Click the button below to report an issue, check your ticket status, or toggle premium AI mode.",
        reply_markup=keyboard,
    )


@router.message(F.text == "🎫 Create New Ticket", StateFilter("*"))
async def start_creation(message: Message, state: FSMContext):
    await clear_state_preserving_ai_mode(state)
    await state.set_state(TicketForm.waiting_for_vehicle)
    data = await state.get_data()
    print(f"[AI FLOW] start_creation ai_mode={data.get('ai_mode', False)} state={await state.get_state()}")
    await message.answer(
        "Which vehicle is affected? Please enter the license plate:",
        reply_markup=ReplyKeyboardRemove(),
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

    kb = [[KeyboardButton(text="✅ Done (No Media)")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Got it. Optional: send photos or a video. Click 'Done' when finished.",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_description, F.voice)
async def reject_manual_voice_description(message: Message, state: FSMContext):
    await message.answer(
        "🎤 Voice messages are only supported in AI Mode. "
        "Please click the '🤖 Switch to AI Mode' button or type your description here."
    )


@router.message(TicketForm.waiting_for_vehicle, F.text)
async def process_vehicle(message: Message, state: FSMContext):
    vehicle_text = message.text.strip()
    vehicle_id = await asyncio.to_thread(find_vehicle_id, vehicle_text)

    if not vehicle_id:
        await message.answer(
            "I couldn't match that vehicle. Please enter a valid license plate:"
        )
        return

    await state.update_data(vehicle_id=vehicle_id)
    current_data = await state.get_data()
    ai_mode = current_data.get("ai_mode", False)
    print(f"[AI FLOW] process_vehicle vehicle_id={vehicle_id} ai_mode={ai_mode} state={await state.get_state()}")

    if ai_mode:
        await state.set_state(TicketForm.waiting_for_ai_description)
        await message.answer(
            "Please describe your issue in one message (e.g., 'The front left tire is flat on my truck, it's urgent!').",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await state.set_state(TicketForm.waiting_for_category)
    category_buttons = await asyncio.to_thread(get_category_buttons)
    keyboard = ReplyKeyboardMarkup(keyboard=category_buttons, resize_keyboard=True)
    await message.answer(
        "Choose a category for this ticket:",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_category, F.text)
async def process_category(message: Message, state: FSMContext):
    category_text = message.text.strip()
    category_id = await asyncio.to_thread(find_category_id, category_text)

    if not category_id:
        category_buttons = await asyncio.to_thread(get_category_buttons)
        keyboard = ReplyKeyboardMarkup(keyboard=category_buttons, resize_keyboard=True)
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
            "I lost the selected vehicle. Please start again by creating a new ticket."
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
        "🤖 <b>AI Preview</b>\n\n"
        f"<b>Title:</b> {title}\n"
        f"<b>Description:</b> {ai_description}\n"
        f"<b>Category:</b> {category_name}\n"
        f"<b>Priority:</b> {priority_name}\n\n"
    )
    
    if ai_suggestion:
        preview_text += f"📋 <b>Immediate SOP Instructions:</b>\n<i>{ai_suggestion}</i>\n\n"
        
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
    if not issue_text:
        await message.answer(
            "Please describe your issue in one message so I can extract the right category, priority, and title."
        )
        return
    await _analyze_and_preview_ai_description(message, state, issue_text)


@router.message(TicketForm.waiting_for_ai_description, F.voice)
async def process_ai_voice_description(message: Message, state: FSMContext):
    await message.answer("🎤 Processing your voice message, please wait...")
    
    voice = message.voice
    file_id = voice.file_id
    
    try:
        file = await message.bot.get_file(file_id)
        file_io = io.BytesIO()
        await message.bot.download_file(file.file_path, file_io)
        voice_bytes = file_io.getvalue()
    except Exception as exc:
        print(f"[AI Voice] Failed to download voice message: {exc}")
        await message.answer("❌ Failed to download your voice message. Please try sending it again or typing your description.")
        return
    
    # 1. Transcribe
    try:
        from src.bot.gladia_service import transcribe_audio_bytes
        transcript = await transcribe_audio_bytes(voice_bytes)
        print(f"[AI Voice] Transcribed: {transcript}")
    except Exception as exc:
        import traceback
        print(f"[AI Voice] Transcription failed: {exc}")
        traceback.print_exc()
        await message.answer("❌ Sorry, I couldn't transcribe your voice message. Please try speaking clearly, resending the voice message, or typing your description.")
        return
        
    if not transcript:
        await message.answer("❌ I couldn't hear any text in that voice message. Please try speaking clearly, resending the voice message, or typing your description.")
        return
        
    await message.answer(f"📝 <b>Transcribed Description:</b>\n<i>{transcript}</i>", parse_mode="HTML")
    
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
    
    kb = [[KeyboardButton(text="⏭️ Skip Media")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await message.answer(
        "✅ Extraction confirmed!\n\n"
        "Attach any photos/videos or click 'Skip Media' to finish.",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_ai_preview_confirmation, F.text == "✏️ Edit Info")
async def edit_ai_ticket(message: Message, state: FSMContext):
    """User wants to edit the AI extraction - switch to manual flow modification"""
    await state.set_state(TicketForm.waiting_for_ai_edit_category)
    
    category_buttons = await asyncio.to_thread(get_category_buttons)
    keyboard = ReplyKeyboardMarkup(keyboard=category_buttons, resize_keyboard=True)
    
    await message.answer(
        "Current category selected. Choose a different one or keep it:",
        reply_markup=keyboard,
    )


@router.message(TicketForm.waiting_for_ai_edit_category, F.text)
async def edit_ai_category(message: Message, state: FSMContext):
    """Handle category edit in AI flow"""
    category_text = message.text.strip()
    category_id = await asyncio.to_thread(find_category_id, category_text)

    if not category_id:
        category_buttons = await asyncio.to_thread(get_category_buttons)
        keyboard = ReplyKeyboardMarkup(keyboard=category_buttons, resize_keyboard=True)
        await message.answer(
            "I couldn't match that category. Please select from the options:",
            reply_markup=keyboard,
        )
        return

    await state.update_data(ai_extracted_category_id=category_id)
    await state.set_state(TicketForm.waiting_for_ai_edit_title)
    await message.answer(
        "Now edit the title (or press 'Done' to keep the AI-generated one):",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Done with title")]], resize_keyboard=True),
    )


@router.message(TicketForm.waiting_for_ai_edit_title, F.text)
async def edit_ai_title(message: Message, state: FSMContext):
    """Handle title edit in AI flow"""
    if message.text != "Done with title":
        await state.update_data(ai_extracted_title=message.text.strip())
    
    await state.set_state(TicketForm.waiting_for_ai_edit_description)
    await message.answer(
        "Now edit the description (or press 'Done' to keep the original):",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Done with description")]], resize_keyboard=True),
    )


@router.message(TicketForm.waiting_for_ai_edit_description, F.text)
async def edit_ai_description(message: Message, state: FSMContext):
    """Handle description edit in AI flow"""
    if message.text != "Done with description":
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
        "🤖 <b>AI Preview (Edited)</b>\n\n"
        f"<b>Title:</b> {title}\n"
        f"<b>Description:</b> {data.get('ai_extracted_description')}\n"
        f"<b>Category:</b> {category_name}\n"
        f"<b>Priority:</b> {priority_name}\n\n"
    )
    if ai_suggestion:
        preview_text += f"📋 <b>Immediate SOP Instructions:</b>\n<i>{ai_suggestion}</i>\n\n"
        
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
    await message.answer(
        "❌ Ticket creation cancelled.",
        reply_markup=ReplyKeyboardRemove(),
    )
    
    data = await state.get_data()
    ai_mode = data.get("ai_mode", False)
    
    keyboard = build_main_menu(ai_mode)
    await message.answer(
        "What would you like to do next?",
        reply_markup=keyboard,
    )
    await clear_state_preserving_ai_mode(state)


# Capture Media for AI Flow (Photo/Video)
@router.message(TicketForm.waiting_for_ai_media, F.photo | F.video)
async def handle_ai_media(message: Message, state: FSMContext):
    """Handle media upload in AI flow"""
    data = await state.get_data()
    media_list = data.get("media_ids", [])

    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)

    await state.update_data(media_ids=media_list)
    
    kb = [[KeyboardButton(text="✅ Finish Media")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        f"Attached {len(media_list)} file(s). Send more or click 'Finish Media'.",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_ai_media, F.text.in_(["⏭️ Skip Media", "✅ Finish Media"]))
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
            await message.answer("Uploading your media, please wait...")
            await _process_ticket_media(message.bot, ticket_id, driver_id, media_ids)

        voice_attachment = user_data.get("voice_attachment")
        if voice_attachment:
            await asyncio.to_thread(
                add_ticket_attachments,
                ticket_id,
                driver_id,
                [voice_attachment]
            )

        success_response = f"🚛 Ticket submitted successfully! (ID: {ticket_id})"
        if ai_suggestion:
            success_response += f"\n\n🚨 <b>Reminder SOP Action Plan:</b>\n{ai_suggestion}"

        await message.answer(
            success_response,
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="HTML"
        )
    except Exception as exc:
        print(f"Ticket creation failed: {exc}")
        await message.answer(
            "Sorry, I couldn't save your ticket right now. Please try again later.",
            reply_markup=ReplyKeyboardRemove(),
        )
    finally:
        ai_mode = user_data.get("ai_mode", False)
        keyboard = build_main_menu(ai_mode)
        await message.answer(
            "What would you like to do next?",
            reply_markup=keyboard,
        )
        await clear_state_preserving_ai_mode(state)


# --- REGULAR USUAL MODE FLOW ---
@router.message(TicketForm.waiting_for_media, F.photo | F.video)
async def handle_media(message: Message, state: FSMContext):
    """Handle media upload in regular flow"""
    data = await state.get_data()
    media_list = data.get("media_ids", [])

    file_id = message.photo[-1].file_id if message.photo else message.video.file_id
    media_list.append(file_id)

    await state.update_data(media_ids=media_list)
    
    kb = [[KeyboardButton(text="✅ Finish Media")]]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        f"Attached {len(media_list)} file(s). Send more or click 'Finish Media'.",
        reply_markup=keyboard
    )


@router.message(TicketForm.waiting_for_media, F.text.in_(["✅ Done (No Media)", "✅ Finish Media"]))
async def finalize_ticket(message: Message, state: FSMContext):
    user_data = await state.get_data()
    description = user_data.get("description")
    vehicle_id = user_data.get("vehicle_id")
    ticket_category_id = user_data.get("ticket_category_id")
    ticket_category_name = user_data.get("ticket_category_name", "General")

    if not description or not vehicle_id or not ticket_category_id:
        await message.answer(
            "I need a description, vehicle, and category to create the ticket. Please try again.",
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
            await message.answer("Uploading your media, please wait...")
            await _process_ticket_media(message.bot, ticket_id, driver_id, media_ids)

        await message.answer(
            f"Ticket submitted successfully! 🚛\nTicket ID: {ticket_id}",
            reply_markup=ReplyKeyboardRemove(),
        )
        
        data = await state.get_data()
        ai_mode = data.get("ai_mode", False)
        await message.answer(
            "What would you like to do next?",
            reply_markup=build_main_menu(ai_mode),
        )
    except Exception as exc:
        print(f"Ticket creation failed: {exc}")
        await message.answer(
            "Sorry, I couldn't save your ticket right now. Please try again later.",
            reply_markup=ReplyKeyboardRemove(),
        )
    finally:
        await clear_state_preserving_ai_mode(state)


# --- GENERAL INTERFACE SYSTEM ---
@router.message(F.text == "📋 Check Ticket Status", StateFilter("*"))
async def start_status_check(message: Message, state: FSMContext):
    await state.set_state(TicketForm.viewing_tickets)
    chat_id = str(message.chat.id)
    
    user_tickets = await asyncio.to_thread(get_user_tickets, chat_id)
    
    if not user_tickets:
        await message.answer(
            "You don't have any tickets yet. Create one by clicking '🎫 Create New Ticket'."
        )
        await clear_state_preserving_ai_mode(state)
        return
    
    kb = []
    ticket_lookup = {}
    for ticket in user_tickets:
        button_text = f"{ticket['title']} ({ticket['status']})"
        ticket_lookup[button_text] = ticket['id']
        kb.append([KeyboardButton(text=button_text)])
    kb.append([KeyboardButton(text="🔙 Back")])

    await state.update_data(ticket_lookup=ticket_lookup)
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer(
        "Select a ticket to view details:",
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
            await message.answer("I couldn't find that ticket. Please choose one from the list.")
            return

        chat_id = str(message.chat.id)
        ticket_details = await asyncio.to_thread(get_ticket_details, ticket_id, chat_id)

        if not ticket_details:
            await message.answer("Ticket not found or access denied.")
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
        await message.answer("Error retrieving ticket details.")


@router.message(TicketForm.viewing_tickets, F.text.in_(["🔙 Back"]))
async def back_to_main(message: Message, state: FSMContext):
    data = await state.get_data()
    ai_mode = data.get("ai_mode", False)
    keyboard = build_main_menu(ai_mode)
    await message.answer(
        "Main menu",
        reply_markup=keyboard,
    )
    await clear_state_preserving_ai_mode(state)


def format_ticket_details(ticket: dict) -> str:
    """Format ticket details for display including AI instructions if populated"""
    status_emoji = {
        "OPEN": "🟢",
        "IN_PROGRESS": "🔵", 
        "PENDING": "🟡",
        "RESOLVED": "✅"
    }
    emoji = status_emoji.get(ticket.get("status", "OPEN"), "⚪")
    
    text_blob = (
        f"{emoji} <b>Status:</b> {ticket.get('status', 'Unknown')}\n"
        f"<b>Category:</b> {ticket.get('category', 'N/A')}\n"
        f"<b>Vehicle:</b> {ticket.get('vehicle', 'N/A')}\n"
        f"<b>Title:</b> {ticket.get('title', 'N/A')}\n"
        f"<b>Description:</b> {ticket.get('description', 'N/A')}\n"
        f"<b>Created:</b> {ticket.get('created_at', 'N/A')}\n"
    )
    
    # Updated text layout extraction targeting unified property key
    if ticket.get("ai_suggestion"):
        text_blob += f"\n📋 <b>AI SOP Solution Plan:</b>\n<i>{ticket['ai_suggestion']}</i>\n"
        
    return text_blob


@router.message(Command("premium"), StateFilter("*"))
@router.message(F.text.in_(["🤖 Switch to AI Mode", "🎫 Switch to Usual Mode"]), StateFilter("*"))
async def toggle_ai_mode(message: Message, state: FSMContext):
    data = await state.get_data()
    current_mode = data.get("ai_mode", False)
    new_mode = not current_mode
    await state.update_data(ai_mode=new_mode)
    await clear_state_preserving_ai_mode(state)

    mode_text = "ENABLED (AI Flow)" if new_mode else "DISABLED (Manual Flow)"
    await message.answer(f"🚀 AI Premium Mode {mode_text}")
    
    # Refresh keyboard immediately with new mode
    keyboard = build_main_menu(new_mode)
    await message.answer(
        "Use '🎫 Create New Ticket' to start a new issue with the selected mode.",
        reply_markup=keyboard,
    )


# AI Chat Handler (Only triggers if NOT in a ticket-creation state)
@router.message(StateFilter(None), F.text, ~F.text.in_(["🎫 Create New Ticket", "📋 Check Ticket Status", "🤖 Switch to AI Mode", "🎫 Switch to Usual Mode"]))
async def handle_chat(message: Message, state: FSMContext):
    if message.text.startswith("/"):
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    ai_answer = await get_ai_response(message.text)
    await message.answer(ai_answer)