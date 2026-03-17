from pydantic import BaseModel, ConfigDict


class PriorityLevel(BaseModel):
    id: int
    code: str
    label: str
    sort_order: int

    model_config = ConfigDict(from_attributes=True)

