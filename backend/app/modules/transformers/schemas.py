from pydantic import BaseModel


class TransformerOut(BaseModel):
    id: int
    unit_id: str
    name: str
    capacity_mva: float
    voltage: str
    age_years: int
    status: str
    health: float | None = None

    model_config = {"from_attributes": True}
