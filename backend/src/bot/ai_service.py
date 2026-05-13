# src/bot/ai_service.py
import os
import json
from mistralai.client import Mistral
from typing import Dict, Any

class AIService:
    def __init__(self):
        self.client = Mistral(api_key=os.getenv("LLM_API_KEY"))
        self.model = os.getenv("LLM_MODEL_NAME", "mistral-large")

    async def analyze_description(self, text: str, lookup_data: dict) -> Dict[str, Any]:
        """Extract category, priority, and a short title from a user issue description."""
        categories = lookup_data.get("categories", [])
        priorities = lookup_data.get("priorities", [])

        prompt = f"""
You are a logistics support assistant. The user issue is:
"{text}"

Choose the best match from the available database options.

CATEGORIES:
{json.dumps(categories, indent=2)}

PRIORITIES:
{json.dumps(priorities, indent=2)}

Priority Guidelines:
- LOW: Minor issues that don't affect operations (e.g., cosmetic damage, routine maintenance)
- MEDIUM: Issues that cause some inconvenience but can be worked around (e.g., minor mechanical problems, paperwork delays)
- HIGH: Issues that significantly impact operations but aren't emergencies (e.g., vehicle breakdowns, major delays)
- URGENT: Critical emergencies requiring immediate attention (e.g., accidents, breakdowns blocking routes, safety hazards)

Return ONLY a JSON object with exactly these fields:
- ticket_category_id (int)
- priority_level_id (int)
- title (string)

Use a short title (5-10 words). Do not include any additional text, explanation, or markdown.
"""

        response = await self.client.chat.complete_async(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        
        content = response.choices[0].message.content
        if isinstance(content, dict):
            result = content
        else:
            result = json.loads(content)
        
        print(f"[AI] Raw response: {result}")
        return result


async def get_ai_response(text: str) -> str:
    client = Mistral(api_key=os.getenv("LLM_API_KEY"))
    model = os.getenv("LLM_MODEL_NAME", "mistral-large")
    prompt = f"Answer this user message directly and concisely:\n{text}"

    response = await client.chat.complete_async(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()