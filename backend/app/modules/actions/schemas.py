from pydantic import BaseModel


class ActionOut(BaseModel):
    id: int
    priority: int
    severity: str
    title: str
    description: str
    due_label: str

    model_config = {"from_attributes": True}
