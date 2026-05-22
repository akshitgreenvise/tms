from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.substation import Substation
from app.modules.substations.schemas import SubstationOut

router = APIRouter(prefix="/api/v1/substations", tags=["substations"])


@router.get("/current", response_model=SubstationOut)
async def get_current(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("substations:read")),
) -> SubstationOut:
    result = await db.execute(select(Substation).limit(1))
    substation = result.scalar_one()
    return SubstationOut.model_validate(substation)
