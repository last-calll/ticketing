import os
import tempfile
import asyncio
from gladiaio_sdk import GladiaClient


def transcribe_audio_file(file_path: str) -> str:
    """Synchronous wrapper for Gladia SDK's pre-recorded transcription."""
    api_key = os.getenv("GLADIA_API_KEY")
    if not api_key:
        raise ValueError("GLADIA_API_KEY environment variable is missing!")

    # Get and parse configured languages (defaults to Lithuanian, Turkish, Ukrainian, Russian, and English)
    langs_str = os.getenv("GLADIA_TRANSCRIPTION_LANGUAGES", "lt,tr,uk,ru,en")
    languages = [lang.strip() for lang in langs_str.split(",") if lang.strip()]

    # Initialize Gladia Client
    client = GladiaClient(api_key=api_key).prerecorded()

    # Configure transcription options
    options = {
        "language_config": {
            "languages": languages,
        }
    }

    # transcribe() uploads the local file, polls, and returns once done
    print(
        f"[Gladia] Sending transcription request for {file_path} with languages: {languages}"
    )
    response = client.transcribe(file_path, options=options)

    if response and response.status == "error":
        raise ValueError(f"Gladia API error (code {response.error_code})")

    # Extract the full transcript text from the PreRecordedV2Response dataclass safely
    if response and response.result and response.result.transcription:
        return response.result.transcription.full_transcript.strip()
    return ""


async def transcribe_audio_bytes(audio_bytes: bytes) -> str:
    """Asynchronous wrapper that writes bytes to a temp file and runs Gladia in a worker thread."""

    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        transcript = await asyncio.to_thread(transcribe_audio_file, tmp_path)
        return transcript
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
