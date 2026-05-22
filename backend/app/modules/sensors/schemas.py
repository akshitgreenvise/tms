from datetime import datetime

from pydantic import BaseModel


class SensorReadingOut(BaseModel):
    transformer_id: int
    unit_id: str
    recorded_at: datetime
    health: float
    lug_temp: float
    winding_temp: float
    oil_level: float
    oil_temp: float
    phase_r_i: float
    phase_y_i: float
    phase_b_i: float
    phase_r_v: float
    phase_y_v: float
    phase_b_v: float
    load_pct: float
    power_factor: float
    frequency_hz: float
    status: str

    model_config = {"from_attributes": True}


class SensorHistoryOut(BaseModel):
    timestamps: list[str]
    phase_r: list[float]
    phase_y: list[float]
    phase_b: list[float]
    winding_temp: list[float]


class SensorPayloadOut(BaseModel):
    mqtt_topic: str
    timestamp: str
    device_id: str
    firmware: str
    sensors: dict
    health_score: float
    weather: dict
