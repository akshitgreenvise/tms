from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.modules.transformers import service
from app.modules.transformers.schemas import TransformerOut

router = APIRouter(prefix="/api/v1/transformers", tags=["transformers"])


@router.get("", response_model=list[TransformerOut])
async def list_all(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("transformers:read")),
) -> list[TransformerOut]:
    rows = await service.list_transformers(db)
    return [
        TransformerOut(
            id=tx.id,
            unit_id=tx.unit_id,
            name=tx.name,
            capacity_mva=tx.capacity_mva,
            voltage=tx.voltage,
            age_years=tx.age_years,
            status=reading.status if reading else tx.status,
            health=reading.health if reading else None,
        )
        for tx, reading in rows
    ]


@router.get("/{unit_id}", response_model=TransformerOut)
async def get_one(
    unit_id: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("transformers:read")),
) -> TransformerOut:
    tx = await service.get_transformer(db, unit_id)
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transformer not found")
    rows = await service.list_transformers(db)
    reading = next((r for t, r in rows if t.id == tx.id), None)
    return TransformerOut(
        id=tx.id,
        unit_id=tx.unit_id,
        name=tx.name,
        capacity_mva=tx.capacity_mva,
        voltage=tx.voltage,
        age_years=tx.age_years,
        status=reading.status if reading else tx.status,
        health=reading.health if reading else None,
    )
