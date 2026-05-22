from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.alert import Alert
from app.models.fault import FaultPrediction
from app.models.sensor import SensorReading
from app.models.transformer import Transformer
from app.modules.dashboard.schemas import DashboardSummary

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def summary(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("dashboard:read")),
) -> DashboardSummary:
    tx_result = await db.execute(select(Transformer))
    transformers = list(tx_result.scalars().all())
    health_vals: list[float] = []
    total_load = 0.0
    max_fault = 0.0

    for tx in transformers:
        reading_result = await db.execute(
            select(SensorReading)
            .where(SensorReading.transformer_id == tx.id)
            .order_by(SensorReading.recorded_at.desc())
            .limit(1)
        )
        reading = reading_result.scalar_one_or_none()
        if reading:
            health_vals.append(reading.health)
            total_load += tx.capacity_mva * reading.load_pct / 100
        fault_result = await db.execute(
            select(func.max(FaultPrediction.probability_pct)).where(FaultPrediction.transformer_id == tx.id)
        )
        fault_max = fault_result.scalar() or 0
        max_fault = max(max_fault, float(fault_max))

    alert_result = await db.execute(select(Alert).where(Alert.status == "open"))
    alerts = list(alert_result.scalars().all())
    critical = sum(1 for a in alerts if a.level == "critical")
    warning = sum(1 for a in alerts if a.level in ("warn", "danger"))

    avg_health = round(sum(health_vals) / len(health_vals)) if health_vals else 0
    return DashboardSummary(
        fleet_health_avg=avg_health,
        active_alerts=len(alerts),
        critical_alerts=critical,
        warning_alerts=warning,
        total_load_mva=round(total_load, 0),
        max_fault_pct=max_fault,
        transformer_count=len(transformers),
    )
