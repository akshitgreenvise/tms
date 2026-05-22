from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    transformer_id: Mapped[int] = mapped_column(ForeignKey("transformers.id"), index=True)
    sensor_type: Mapped[str] = mapped_column(String(64), nullable=False, default="temperature", server_default=text("'temperature'"))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    health: Mapped[float] = mapped_column(default=0)
    lug_temp: Mapped[float] = mapped_column(default=0)
    winding_temp: Mapped[float] = mapped_column(default=0)
    oil_level: Mapped[float] = mapped_column(default=0)
    oil_temp: Mapped[float] = mapped_column(default=0)
    phase_r_i: Mapped[float] = mapped_column(default=0)
    phase_y_i: Mapped[float] = mapped_column(default=0)
    phase_b_i: Mapped[float] = mapped_column(default=0)
    phase_r_v: Mapped[float] = mapped_column(default=0)
    phase_y_v: Mapped[float] = mapped_column(default=0)
    phase_b_v: Mapped[float] = mapped_column(default=0)
    load_pct: Mapped[float] = mapped_column(default=0)
    power_factor: Mapped[float] = mapped_column(default=0.94)
    frequency_hz: Mapped[float] = mapped_column(default=49.9)
    status: Mapped[str] = mapped_column(String(32), default="good")
