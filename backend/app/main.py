import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
import app.models  # register ORM models before create_all
from fastapi.staticfiles import StaticFiles
from app.modules.actions.router import router as actions_router
from app.modules.alerts.router import router as alerts_router
from app.modules.auth.router import router as auth_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.faults.router import router as faults_router
from app.modules.sensors.router import router as sensors_router
from app.modules.substations.router import router as substations_router
from app.modules.users.router import router as users_router
from app.modules.transformers.router import router as transformers_router
from app.modules.weather.router import router as weather_router
from app.services.sensor_simulator import run_sensor_simulator
from app.modules.branding.router import router as branding_router

settings = get_settings()
stop_event = asyncio.Event()
simulator_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global simulator_task
    await init_db()
    stop_event.clear()
    if not settings.disable_builtin_simulator:
        simulator_task = asyncio.create_task(run_sensor_simulator(stop_event))
    yield
    stop_event.set()
    if simulator_task:
        await simulator_task


app = FastAPI(title=settings.app_name, lifespan=lifespan)

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static assets (client branding, images)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_router)
app.include_router(substations_router)
app.include_router(users_router)
app.include_router(transformers_router)
app.include_router(sensors_router)
app.include_router(faults_router)
app.include_router(alerts_router)
app.include_router(actions_router)
app.include_router(weather_router)
app.include_router(dashboard_router)
app.include_router(branding_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
