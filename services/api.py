from contextlib import closing
from typing import Any

import psycopg2
from fastapi import Depends, FastAPI, HTTPException, Query
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

from services.config import settings

app = FastAPI(title="Transformer Management System API")
db_pool: pool.SimpleConnectionPool | None = None


def get_db() -> Any:
    global db_pool
    if db_pool is None:
        raise HTTPException(status_code=500, detail="Database pool is not initialized")
    conn = db_pool.getconn()
    try:
        yield conn
    finally:
        db_pool.putconn(conn)


@app.on_event("startup")
def startup_event() -> None:
    global db_pool
    db_pool = psycopg2.pool.SimpleConnectionPool(
        1,
        10,
        dsn=settings.database_url,
    )


@app.on_event("shutdown")
def shutdown_event() -> None:
    global db_pool
    if db_pool is not None:
        db_pool.closeall()


@app.get("/")
def root() -> dict[str, str]:
    return {
        "status": "Transformer Management System API",
        "environment": settings.SERVICE_ENV,
    }


@app.get("/transformers")
def list_transformers(db: Any = Depends(get_db)) -> list[dict]:
    with closing(db.cursor(cursor_factory=RealDictCursor)) as cursor:
        cursor.execute(
            "SELECT id, unit_id, name, location, capacity_kva, installed_date, status FROM transformers ORDER BY id"
        )
        return cursor.fetchall()


@app.get("/readings/{transformer_id}")
def get_readings(
    transformer_id: int,
    limit: int = Query(100, ge=1, le=100),
    db: Any = Depends(get_db),
) -> list[dict]:
    with closing(db.cursor(cursor_factory=RealDictCursor)) as cursor:
        cursor.execute(
            "SELECT id, transformer_id, sensor_type, value, unit, timestamp, created_at "
            "FROM sensor_readings WHERE transformer_id = %s ORDER BY timestamp DESC LIMIT %s",
            (transformer_id, limit),
        )
        return cursor.fetchall()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("services.api:app", host=settings.API_HOST, port=settings.API_PORT, log_level="info")
