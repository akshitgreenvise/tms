from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.fault import FaultPrediction
from app.models.transformer import Transformer
from app.modules.faults.schemas import FaultOut

router = APIRouter(prefix="/api/v1/transformers", tags=["faults"])


@router.get("/{unit_id}/fault-predictions", response_model=list[FaultOut])
async def fault_predictions(
    unit_id: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("faults:read")),
) -> list[FaultOut]:
    tx_result = await db.execute(select(Transformer).where(Transformer.unit_id == unit_id))
    tx = tx_result.scalar_one_or_none()
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transformer not found")
    result = await db.execute(
        select(FaultPrediction)
        .where(FaultPrediction.transformer_id == tx.id)
        .order_by(FaultPrediction.sort_order)
    )
    return [FaultOut.model_validate(f) for f in result.scalars().all()]
