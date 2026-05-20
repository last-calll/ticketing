# src/bot/ai_service.py
import os
import json
from litellm import acompletion
from typing import Dict, Any
from pydantic import BaseModel, Field

# Import the templates from your prompts file
from src.bot.prompts import ISSUE_ANALYSIS_PROMPT, DIRECT_RESPONSE_PROMPT

# This enforces the exact schema the reviewer mentioned. 
# LiteLLM uses this to force the LLM to reply with matching types.
class TicketAnalysis(BaseModel):
    ticket_category_id: int = Field(description="The matching database ID for the category")
    priority_level_id: int = Field(description="The matching database ID for the priority level")
    title: str = Field(description="A short summary title between 5 to 10 words")


class AIService:
    def __init__(self):
        # LiteLLM infers the provider from the prefix (e.g., "mistral/mistral-large" or "ollama/gemma")
        self.model = os.getenv("LLM_MODEL_NAME", "mistral/mistral-large")

    async def analyze_description(self, text: str, lookup_data: dict) -> Dict[str, Any]:
        """Extract category, priority, and a short title from a user issue description."""
        categories = lookup_data.get("categories", [])
        priorities = lookup_data.get("priorities", [])

        prompt = ISSUE_ANALYSIS_PROMPT.format(
            text=text,
            categories=json.dumps(categories, indent=2),
            priorities=json.dumps(priorities, indent=2)
        )

        # LiteLLM normalizes structured outputs across providers
        response = await acompletion(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format=TicketAnalysis,
            api_key=os.getenv("LLM_API_KEY")
        )
        # LiteLLM parses the response directly into your Pydantic object
        structured_content = response.choices[0].message.content
        
        # If it's already a string, load it; if it's an object/dict, use it directly
        if isinstance(structured_content, str):
            result = json.loads(structured_content)
        else:
            result = structured_content

        print(f"[AI] Structured response: {result}")
        return result


async def get_ai_response(text: str) -> str:
    model = os.getenv("LLM_MODEL_NAME", "mistral/mistral-large")
    prompt = DIRECT_RESPONSE_PROMPT.format(text=text)

    response = await acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()