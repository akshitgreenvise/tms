from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.recommended_action import RecommendedAction
from app.modules.actions.schemas import ActionOut

router = APIRouter(prefix="/api/v1/actions", tags=["actions"])


@router.get("/recommended", response_model=list[ActionOut])
async def recommended(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("actions:read")),
) -> list[ActionOut]:
    result = await db.execute(select(RecommendedAction).order_by(RecommendedAction.priority))
    return [ActionOut.model_validate(a) for a in result.scalars().all()]
