import os
import json
from litellm import acompletion
from typing import Dict, Any
from pydantic import BaseModel, Field
from src.bot.rag_service import RAGService

# Import the templates from your prompts file
from src.bot.prompts import ISSUE_CLASSIFICATION_PROMPT, ISSUE_RAG_SOLUTION_PROMPT, DIRECT_RESPONSE_PROMPT

# Enforces the schema directly matching your backend database column name
class TicketAnalysis(BaseModel):
    ticket_category_id: int = Field(description="The matching database ID for the category")
    priority_level_id: int = Field(description="The matching database ID for the priority level")
    title: str = Field(description="A short summary title between 5 to 10 words")
    description: str = Field(description="A clear, professional summary of the issue translated to English if necessary")
    ai_suggestion: str = Field(description="Step-by-step instructions derived ONLY from the provided company SOP context guidelines to assist the driver immediately")


class AIService:
    def __init__(self):
        self.classify_model = os.getenv("LLM_CLASSIFY_MODEL", "mistral/mistral-small")
        self.rag_model = os.getenv("LLM_RAG_GENERATION_MODEL", os.getenv("LLM_MODEL_NAME", "mistral/mistral-large"))
        self.rag = RAGService()

    async def analyze_description(self, text: str, lookup_data: dict) -> Dict[str, Any]:
        """Extract category, priority, a short title, and SOP solution from a user issue description using RAG."""
        categories = lookup_data.get("categories", [])
        priorities = lookup_data.get("priorities", [])

        classification_prompt = ISSUE_CLASSIFICATION_PROMPT.format(
            text=text,
            categories=json.dumps(categories, indent=2),
            priorities=json.dumps(priorities, indent=2),
        )

        print("[AI] Running classification using", self.classify_model)
        classification_response = await acompletion(
            model=self.classify_model,
            messages=[{"role": "user", "content": classification_prompt}],
            api_key=os.getenv("LLM_API_KEY"),
        )

        classification_content = classification_response.choices[0].message.content
        if isinstance(classification_content, str):
            classification = json.loads(classification_content)
        elif hasattr(classification_content, "model_dump"):
            classification = classification_content.model_dump()
        else:
            classification = dict(classification_content)

        print(f"[AI] Classification result: {classification}")

        context_guidelines = await self.rag.retrieve_context(query=text, top_k=2)
        prompt = ISSUE_RAG_SOLUTION_PROMPT.format(
            context=context_guidelines,
            text=text,
            category_id=classification.get("ticket_category_id"),
            priority_id=classification.get("priority_level_id"),
            title=classification.get("title"),
        )

        print("[AI] Running RAG generation using", self.rag_model)
        response = await acompletion(
            model=self.rag_model,
            messages=[{"role": "user", "content": prompt}],
            api_key=os.getenv("LLM_API_KEY"),
        )

        ai_suggestion = response.choices[0].message.content.strip()
        print(f"[AI] Generated RAG suggestion: {ai_suggestion}")

        result = {
            "ticket_category_id": classification.get("ticket_category_id"),
            "priority_level_id": classification.get("priority_level_id"),
            "title": classification.get("title"),
            "description": classification.get("description"),
            "ai_suggestion": ai_suggestion,
        }

        print(f"[AI] Structured response with RAG: {result}")
        return result


async def get_ai_response(text: str) -> str:
    model = os.getenv("LLM_RAG_GENERATION_MODEL", os.getenv("LLM_MODEL_NAME", "mistral/mistral-large"))
    prompt = DIRECT_RESPONSE_PROMPT.format(text=text)

    response = await acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        api_key=os.getenv("LLM_API_KEY")
    )
    return response.choices[0].message.content.strip()