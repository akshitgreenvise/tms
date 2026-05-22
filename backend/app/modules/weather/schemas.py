from pydantic import BaseModel


class WeatherOut(BaseModel):
    temp_c: float
    humidity_pct: float
    wind_kmh: float
    pressure_hpa: float
    heat_index_c: float
    icon: str

    model_config = {"from_attributes": True}
