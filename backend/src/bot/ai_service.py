import os
import json
from litellm import acompletion
from typing import Dict, Any
from pydantic import BaseModel, Field
from src.bot.rag_service import RAGService

# Import the templates from your prompts file
from src.bot.prompts import ISSUE_ANALYSIS_PROMPT, DIRECT_RESPONSE_PROMPT

# Enforces the schema directly matching your backend database column name
class TicketAnalysis(BaseModel):
    ticket_category_id: int = Field(description="The matching database ID for the category")
    priority_level_id: int = Field(description="The matching database ID for the priority level")
    title: str = Field(description="A short summary title between 5 to 10 words")
    ai_suggestion: str = Field(description="Step-by-step instructions derived ONLY from the provided company SOP context guidelines to assist the driver immediately")


class AIService:
    def __init__(self):
        # LiteLLM infers the provider from the prefix (e.g., "mistral/mistral-large")
        self.model = os.getenv("LLM_MODEL_NAME", "mistral/mistral-large")
        self.rag = RAGService()

    async def analyze_description(self, text: str, lookup_data: dict) -> Dict[str, Any]:
        """Extract category, priority, a short title, and SOP solution from a user issue description using RAG."""
        categories = lookup_data.get("categories", [])
        priorities = lookup_data.get("priorities", [])

        # 1. Fetch matching document context snippets from your local 219 ChromaDB chunks
        context_guidelines = await self.rag.retrieve_context(query=text, top_k=2)

        # 2. Inject context, text, categories, and priorities into your prompt template
        prompt = ISSUE_ANALYSIS_PROMPT.format(
            context=context_guidelines,
            text=text,
            categories=json.dumps(categories, indent=2),
            priorities=json.dumps(priorities, indent=2)
        )

        # LiteLLM normalizes structured outputs across providers using the Pydantic schema
        response = await acompletion(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format=TicketAnalysis,
            api_key=os.getenv("LLM_API_KEY")
        )
        
        structured_content = response.choices[0].message.content
        
        # Parse output safely depending on how the underlying model yields data
        if isinstance(structured_content, str):
            result = json.loads(structured_content)
        elif hasattr(structured_content, "model_dump"):
            result = structured_content.model_dump()
        else:
            result = dict(structured_content)

        print(f"[AI] Structured response with RAG: {result}")
        return result


async def get_ai_response(text: str) -> str:
    model = os.getenv("LLM_MODEL_NAME", "mistral/mistral-large")
    prompt = DIRECT_RESPONSE_PROMPT.format(text=text)

    response = await acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        api_key=os.getenv("LLM_API_KEY")
    )
    return response.choices[0].message.content.strip()