# TransformerIQ (TMS)

Substation transformer monitoring platform with JWT auth, RBAC, and a modular FastAPI backend.

## Quick start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # optional — defaults work for SQLite
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

API docs: http://127.0.0.1:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — sign in with:

- **Engineer:** `eng_vikas@example.com` / `changeme123`
- **Admin:** `admin@transformeriq.local` / `admin123`

## Architecture
See [ARCHITECTURE.md](ARCHITECTURE.md) for a complete system architecture diagram, component descriptions, development and production setup steps, connectivity details, and a prioritized improvement plan.

- **Backend:** FastAPI modules (`auth`, `transformers`, `sensors`, `alerts`, `actions`, `faults`, `weather`, `dashboard`)
**Database:** Postgres by default for Docker Compose; the backend reads Postgres connection settings from the root `.env` (or use `DATABASE_URL` to override). For quick local single-file usage you can still set a SQLite `DATABASE_URL`, but production and compose setups use Postgres.
- **Auth:** JWT on all `/api/v1/*` routes except `POST /api/v1/auth/login` and `POST /api/v1/auth/refresh`
- **RBAC:** Roles `admin`, `engineer`, `operator`, `viewer` with permission checks per route
- **Live data:** Background task jitters sensor readings every 3s (replaces client-side mock)

## Sensor Data Pipeline

This repository includes a high-frequency sensor data collection system using RabbitMQ and PostgreSQL.

See [SENSOR_PIPELINE.md](SENSOR_PIPELINE.md) for detailed setup and usage.

Quick start:
```bash
docker-compose up -d
```

## Switch database

```env
# PostgreSQL
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tms

# MySQL
DATABASE_URL=mysql+aiomysql://user:password@localhost:3306/tms
```

## Environment files

This repository uses three active environment files:

- Root `.env` — infrastructure and pipeline configuration (Postgres, RabbitMQ, feature flags).
- `backend/.env` — backend-specific secrets and runtime overrides (JWT secret, debug flags). Prefer not to duplicate Postgres credentials here unless intentionally overriding root values.
- `frontend/.env` — frontend/Vite variables (e.g. `VITE_API_BASE_URL`).

Example environment files are kept as `*.example` in the repo. Do not commit actual secret values.
