from datetime import datetime

from pydantic import BaseModel


class AlertOut(BaseModel):
    id: int
    transformer_unit_id: str | None
    level: str
    icon: str
    title: str
    description: str
    action_label: str
    status: str
    created_at: datetime
    time_ago: str = ""

    model_config = {"from_attributes": True}


class AlertUpdate(BaseModel):
    status: str
