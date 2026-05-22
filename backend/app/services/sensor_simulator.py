import asyncio
import random
from copy import copy

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.sensor import SensorReading
from app.models.transformer import Transformer
from app.models.weather import WeatherReading

FAULT_NAMES = [
    "Winding Insulation Degradation",
    "Overheating Risk",
    "Oil Contamination",
    "Phase Imbalance",
    "Bushing Failure",
]


def _jitter(val: float, spread: float = 3.0) -> float:
    return round(val + (random.random() - 0.5) * spread * 2, 1)


def _clamp(val: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, val))


def _derive_status(health: float, winding: float) -> str:
    if health < 40 or winding > 120:
        return "critical"
    if health < 55 or winding > 110:
        return "danger"
    if health < 75 or winding > 90:
        return "warn"
    return "good"


async def tick_sensors() -> None:
    async with AsyncSessionLocal() as db:
        tx_result = await db.execute(select(Transformer))
        transformers = list(tx_result.scalars().all())
        for tx in transformers:
            latest_result = await db.execute(
                select(SensorReading)
                .where(SensorReading.transformer_id == tx.id)
                .order_by(SensorReading.recorded_at.desc())
                .limit(1)
            )
            latest = latest_result.scalar_one_or_none()
            if latest is None:
                continue
            base = copy(latest)
            health = _clamp(_jitter(base.health, 1), 0, 100)
            winding = _clamp(_jitter(base.winding_temp, 2), 20, 140)
            status = _derive_status(health, winding)
            sensor_type = getattr(base, "sensor_type", "temperature")
            reading = SensorReading(
                transformer_id=tx.id,
                sensor_type=sensor_type,
                health=health,
                lug_temp=_clamp(_jitter(base.lug_temp, 2), 20, 120),
                winding_temp=winding,
                oil_level=_clamp(_jitter(base.oil_level, 0.5), 0, 100),
                oil_temp=_clamp(_jitter(base.oil_temp, 1.5), 20, 110),
                phase_r_i=_clamp(_jitter(base.phase_r_i, 3), 0, 500),
                phase_y_i=_clamp(_jitter(base.phase_y_i, 3), 0, 500),
                phase_b_i=_clamp(_jitter(base.phase_b_i, 3), 0, 500),
                phase_r_v=_clamp(_jitter(base.phase_r_v, 0.15), 0, 250),
                phase_y_v=_clamp(_jitter(base.phase_y_v, 0.15), 0, 250),
                phase_b_v=_clamp(_jitter(base.phase_b_v, 0.15), 0, 250),
                load_pct=_clamp(_jitter(base.load_pct, 1.5), 0, 100),
                power_factor=round(0.90 + random.random() * 0.08, 3),
                frequency_hz=round(49.8 + random.random() * 0.4, 1),
                status=status,
            )
            tx.status = status
            db.add(reading)

        weather_result = await db.execute(select(WeatherReading).order_by(WeatherReading.recorded_at.desc()).limit(1))
        weather = weather_result.scalar_one_or_none()
        if weather:
            db.add(
                WeatherReading(
                    substation_id=weather.substation_id,
                    temp_c=round(_clamp(_jitter(weather.temp_c, 1.5), 25, 45), 0),
                    humidity_pct=round(_clamp(_jitter(weather.humidity_pct, 4), 40, 95), 0),
                    wind_kmh=round(_clamp(_jitter(weather.wind_kmh, 3), 0, 40), 0),
                    pressure_hpa=round(_clamp(_jitter(weather.pressure_hpa, 2.5), 990, 1030), 0),
                    heat_index_c=round(_clamp(_jitter(weather.heat_index_c, 2), 30, 50), 0),
                    icon=weather.icon,
                )
            )
        await db.commit()


async def run_sensor_simulator(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await tick_sensors()
        except Exception:
            pass
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=3.0)
        except asyncio.TimeoutError:
            continue
