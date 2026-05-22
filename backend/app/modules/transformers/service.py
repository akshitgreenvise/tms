from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sensor import SensorReading
from app.models.transformer import Transformer


async def list_transformers(db: AsyncSession) -> list[tuple[Transformer, SensorReading | None]]:
    tx_result = await db.execute(select(Transformer).order_by(Transformer.unit_id))
    transformers = list(tx_result.scalars().all())
    out: list[tuple[Transformer, SensorReading | None]] = []
    for tx in transformers:
        reading_result = await db.execute(
            select(SensorReading)
            .where(SensorReading.transformer_id == tx.id)
            .order_by(SensorReading.recorded_at.desc())
            .limit(1)
        )
        out.append((tx, reading_result.scalar_one_or_none()))
    return out


async def get_transformer(db: AsyncSession, unit_id: str) -> Transformer | None:
    result = await db.execute(select(Transformer).where(Transformer.unit_id == unit_id))
    return result.scalar_one_or_none()
