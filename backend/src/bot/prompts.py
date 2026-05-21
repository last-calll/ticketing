# src/bot/prompts.py

ISSUE_ANALYSIS_PROMPT = """
You are a logistics support assistant. The user issue is:
"{text}"

Choose the best match from the available database options.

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

Use a short title (5-10 words). Do not include any additional text, explanation, or markdown.
"""

DIRECT_RESPONSE_PROMPT = """Answer this user message directly and concisely:
{text}"""