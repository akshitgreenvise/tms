from pydantic import BaseModel


class FaultOut(BaseModel):
    fault_name: str
    probability_pct: float

    model_config = {"from_attributes": True}
