from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class WeatherReading(Base):
    __tablename__ = "weather_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    substation_id: Mapped[int] = mapped_column(ForeignKey("substations.id"), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    temp_c: Mapped[float] = mapped_column(default=34)
    humidity_pct: Mapped[float] = mapped_column(default=68)
    wind_kmh: Mapped[float] = mapped_column(default=12)
    pressure_hpa: Mapped[float] = mapped_column(default=1012)
    heat_index_c: Mapped[float] = mapped_column(default=41)
    icon: Mapped[str] = mapped_column(String(8), default="⛅")
