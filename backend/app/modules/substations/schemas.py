from pydantic import BaseModel


class SubstationOut(BaseModel):
    code: str
    name: str
    voltage: str
    grid_zone: str
    mqtt_prefix: str

    model_config = {"from_attributes": True}
