from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permissions
from app.models.weather import WeatherReading
from app.modules.weather.schemas import WeatherOut

router = APIRouter(prefix="/api/v1/weather", tags=["weather"])


@router.get("/current", response_model=WeatherOut)
async def current(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("weather:read")),
) -> WeatherOut:
    result = await db.execute(select(WeatherReading).order_by(WeatherReading.recorded_at.desc()).limit(1))
    reading = result.scalar_one_or_none()
    if reading is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No weather data")
    return WeatherOut.model_validate(reading)
