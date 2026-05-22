from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.alert import Alert
from app.models.transformer import Transformer
from app.modules.alerts.schemas import AlertOut, AlertUpdate

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


def _time_ago(dt: datetime) -> str:
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    mins = int((now - dt).total_seconds() / 60)
    if mins < 1:
        return "just now"
    if mins < 60:
        return f"{mins} min ago"
    hrs = mins // 60
    return f"{hrs} hr ago" if hrs == 1 else f"{hrs} hrs ago"


@router.get("", response_model=list[AlertOut])
async def list_alerts(
    status_filter: str = "open",
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("alerts:read")),
) -> list[AlertOut]:
    result = await db.execute(
        select(Alert).where(Alert.status == status_filter).order_by(Alert.created_at.desc())
    )
    alerts = result.scalars().all()
    out: list[AlertOut] = []
    for alert in alerts:
        unit_id = None
        if alert.transformer_id:
            tx_result = await db.execute(select(Transformer).where(Transformer.id == alert.transformer_id))
            tx = tx_result.scalar_one_or_none()
            unit_id = tx.unit_id if tx else None
        out.append(
            AlertOut(
                id=alert.id,
                transformer_unit_id=unit_id,
                level=alert.level,
                icon=alert.icon,
                title=alert.title,
                description=alert.description,
                action_label=alert.action_label,
                status=alert.status,
                created_at=alert.created_at,
                time_ago=_time_ago(alert.created_at),
            )
        )
    return out


@router.patch("/{alert_id}", response_model=AlertOut)
async def update_alert(
    alert_id: int,
    body: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("alerts:write")),
) -> AlertOut:
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.status = body.status
    await db.commit()
    await db.refresh(alert)
    unit_id = None
    if alert.transformer_id:
        tx_result = await db.execute(select(Transformer).where(Transformer.id == alert.transformer_id))
        tx = tx_result.scalar_one_or_none()
        unit_id = tx.unit_id if tx else None
    return AlertOut(
        id=alert.id,
        transformer_unit_id=unit_id,
        level=alert.level,
        icon=alert.icon,
        title=alert.title,
        description=alert.description,
        action_label=alert.action_label,
        status=alert.status,
        created_at=alert.created_at,
        time_ago=_time_ago(alert.created_at),
    )
