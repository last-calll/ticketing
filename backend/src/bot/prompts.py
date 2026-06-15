# src/bot/prompts.py
from pydantic import BaseModel, Field

class TicketAnalysis(BaseModel):
    ticket_category_id: int = Field(description="The matching database ID for the category")
    priority_level_id: int = Field(description="The matching database ID for the priority level")
    title: str = Field(description="A short summary title between 5 to 10 words")
    description: str = Field(description="A clear, professional summary of the issue translated to English if necessary")


ISSUE_ANALYSIS_PROMPT = """
You are a logistics support assistant. 

--- OFFICIAL COMPANY SOP GUIDELINES (CONTEXT) ---
{context}
-------------------------------------------------

The user issue is:
"{text}"

Choose the best match from the available database options and provide safety instructions.

CATEGORIES:
{categories}

PRIORITIES:
{priorities}

Priority Guidelines:
- LOW: Minor issues that don't affect operations (e.g., cosmetic damage, routine maintenance)
- MEDIUM: Issues that cause some inconvenience but can be worked around (e.g., minor mechanical problems, paperwork delays)
- HIGH: Issues that significantly impact operations but aren't emergencies (e.g., vehicle breakdowns, major delays)
- URGENT: Critical emergencies requiring immediate attention (e.g., accidents, breakdowns blocking routes, safety hazards)

Return ONLY a JSON object with exactly these fields:
- ticket_category_id (int)
- priority_level_id (int)
- title (string)
- suggested_solution (string)

INSTRUCTIONS:
1. Use a short title (5-10 words). 
2. For 'suggested_solution', read the provided Official Company SOP Guidelines (Context) thoroughly. Based ONLY on those guidelines, write clear, step-by-step instructions advising the driver on exactly what physical or safety actions to take right now. 
3. If no matching rules are found in the SOP guidelines for the issue, set 'suggested_solution' to: "Please maintain standard safety protocols, park safely, and await dispatch instructions."
4. Do not include any additional text, explanation, or markdown formatting around the JSON object.
"""

ISSUE_CLASSIFICATION_PROMPT = """
You are a logistics support assistant.

The user issue is:
"{text}"

CATEGORIES:
{categories}

PRIORITIES:
{priorities}

Return ONLY a JSON object with exactly these fields:
- ticket_category_id (int)
- priority_level_id (int)
- title (string) - A clear, summarized title of the issue translated to English if necessary.
- description (string) - A clear, detailed summary of the issue translated to English if necessary. Do not mention anything not stated by the driver.

Do not include any additional text, explanation, or markdown formatting around the JSON object.
"""

ISSUE_RAG_SOLUTION_PROMPT = """
You are a logistics support assistant.

--- OFFICIAL COMPANY SOP GUIDELINES (CONTEXT) ---
{context}
-------------------------------------------------

The user issue is:
"{text}"

Chosen category ID: {category_id}
Chosen priority ID: {priority_id}
Short title: {title}

Using only the official company SOP guidelines above, write clear, step-by-step instructions advising the driver on what to do now.

Return only the solution text, with no extra formatting.
"""
