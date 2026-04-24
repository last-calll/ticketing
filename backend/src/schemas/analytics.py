from pydantic import BaseModel
from typing import Dict

class AnalyticsSummary(BaseModel):
    categories: Dict[str, int]
    statuses: Dict[str, int]
    monthly_solved: Dict[str, int]