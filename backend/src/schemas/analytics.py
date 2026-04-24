from pydantic import BaseModel
from typing import Dict

class AnalyticsSummary(BaseModel):
    categories: Dict[str, int]
    categories_monthly: Dict[str, int]
    statuses: Dict[str, int]
    monthly_solved: Dict[str, int]