import os
from litellm import completion
from dotenv import load_dotenv

load_dotenv()

LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME")

async def get_ai_response(user_text: str):
    """Fetches a response from any model defined in LLM_MODEL_NAME"""
    if not LLM_API_KEY or not LLM_MODEL_NAME:
        return "🤖 AI service is currently unconfigured. (Missing API Key or Model Name)"

    try:
        response = completion(
            model=LLM_MODEL_NAME,
            messages=[{"role": "user", "content": user_text}],
            api_key=LLM_API_KEY
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"🤯 Sorry, my brain glitched: {str(e)}"
    