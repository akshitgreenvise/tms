from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sensor import SensorReading
from app.models.transformer import Transformer


async def latest_reading(db: AsyncSession, unit_id: str) -> tuple[Transformer, SensorReading] | None:
    tx_result = await db.execute(select(Transformer).where(Transformer.unit_id == unit_id))
    tx = tx_result.scalar_one_or_none()
    if tx is None:
        return None
    reading_result = await db.execute(
        select(SensorReading)
        .where(SensorReading.transformer_id == tx.id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(1)
    )
    reading = reading_result.scalar_one_or_none()
    if reading is None:
        return None
    return tx, reading


async def history(db: AsyncSession, unit_id: str, limit: int = 20) -> tuple[Transformer, list[SensorReading]] | None:
    tx_result = await db.execute(select(Transformer).where(Transformer.unit_id == unit_id))
    tx = tx_result.scalar_one_or_none()
    if tx is None:
        return None
    reading_result = await db.execute(
        select(SensorReading)
        .where(SensorReading.transformer_id == tx.id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(limit)
    )
    readings = list(reversed(reading_result.scalars().all()))
    return tx, readings
