import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal, get_db
from app.core.dependencies import require_permissions
from app.core.security import verify_access_token
from app.models.rbac import Role
from app.models.user import User
from app.modules.sensors import service
from app.modules.sensors.schemas import SensorHistoryOut, SensorPayloadOut, SensorReadingOut

router = APIRouter(prefix="/api/v1/transformers", tags=["sensors"])


def _to_out(tx, reading) -> SensorReadingOut:
    return SensorReadingOut(
        transformer_id=tx.id,
        unit_id=tx.unit_id,
        recorded_at=reading.recorded_at,
        health=reading.health,
        lug_temp=reading.lug_temp,
        winding_temp=reading.winding_temp,
        oil_level=reading.oil_level,
        oil_temp=reading.oil_temp,
        phase_r_i=reading.phase_r_i,
        phase_y_i=reading.phase_y_i,
        phase_b_i=reading.phase_b_i,
        phase_r_v=reading.phase_r_v,
        phase_y_v=reading.phase_y_v,
        phase_b_v=reading.phase_b_v,
        load_pct=reading.load_pct,
        power_factor=reading.power_factor,
        frequency_hz=reading.frequency_hz,
        status=reading.status,
    )


async def _get_socket_user(db: AsyncSession, token: str | None) -> User | None:
    if not token:
        return None
    try:
        payload = verify_access_token(token)
    except ValueError:
        return None
    email = payload.get("sub")
    if not email:
        return None
    result = await db.execute(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.email == email, User.is_active.is_(True))
    )
    return result.scalar_one_or_none()


def _can_read_sensors(user: User) -> bool:
    perms = user.permission_codes
    return "admin:all" in perms or "sensors:read" in perms


@router.get("/{unit_id}/readings/latest", response_model=SensorReadingOut)
async def latest(
    unit_id: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("sensors:read")),
) -> SensorReadingOut:
    row = await service.latest_reading(db, unit_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reading not found")
    tx, reading = row
    return _to_out(tx, reading)


@router.websocket("/{unit_id}/readings/live")
async def live_readings(websocket: WebSocket, unit_id: str, token: str | None = None) -> None:
    await websocket.accept()
    last_recorded_at = None
    try:
        while True:
            async with AsyncSessionLocal() as db:
                if last_recorded_at is None:
                    user = await _get_socket_user(db, token)
                    if user is None or not _can_read_sensors(user):
                        await websocket.close(code=1008, reason="Not authorized")
                        return

                row = await service.latest_reading(db, unit_id)
                if row is None:
                    await websocket.close(code=1008, reason="Reading not found")
                    return
                tx, reading = row
                if reading.recorded_at != last_recorded_at:
                    last_recorded_at = reading.recorded_at
                    await websocket.send_json(jsonable_encoder(_to_out(tx, reading)))

            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return


@router.get("/{unit_id}/readings/history", response_model=SensorHistoryOut)
async def reading_history(
    unit_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("sensors:read")),
) -> SensorHistoryOut:
    row = await service.history(db, unit_id, limit=limit)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History not found")
    _tx, readings = row
    return SensorHistoryOut(
        timestamps=[r.recorded_at.isoformat() for r in readings],
        phase_r=[r.phase_r_i for r in readings],
        phase_y=[r.phase_y_i for r in readings],
        phase_b=[r.phase_b_i for r in readings],
        winding_temp=[r.winding_temp for r in readings],
    )


@router.get("/{unit_id}/readings/payload", response_model=SensorPayloadOut)
async def payload(
    unit_id: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_permissions("sensors:read")),
) -> SensorPayloadOut:
    row = await service.latest_reading(db, unit_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reading not found")
    tx, reading = row
    mqtt_id = unit_id.lower().replace("-", "")
    return SensorPayloadOut(
        mqtt_topic=f"substation/alpha/{mqtt_id}/sensors",
        timestamp=reading.recorded_at.isoformat(),
        device_id=tx.unit_id,
        firmware="v2.4.1",
        sensors={
            "lug_temp_c": round(reading.lug_temp, 2),
            "winding_temp_c": round(reading.winding_temp, 2),
            "oil_level_pct": round(reading.oil_level, 2),
            "oil_temp_c": round(reading.oil_temp, 2),
            "phase_R": {"current_A": round(reading.phase_r_i, 1), "voltage_kV": round(reading.phase_r_v, 2)},
            "phase_Y": {"current_A": round(reading.phase_y_i, 1), "voltage_kV": round(reading.phase_y_v, 2)},
            "phase_B": {"current_A": round(reading.phase_b_i, 1), "voltage_kV": round(reading.phase_b_v, 2)},
            "load_pct": round(reading.load_pct, 1),
            "power_factor": round(reading.power_factor, 3),
            "frequency_hz": round(reading.frequency_hz, 2),
        },
        health_score=round(reading.health, 1),
        weather={"ambient_temp_c": 34, "humidity_pct": 68, "wind_kmh": 12, "heat_index_c": 41},
    )
