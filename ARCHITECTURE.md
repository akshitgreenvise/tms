# Transformer Management System — Architecture & Deployment

This document describes the system architecture, service connectivity, development and production setup, and a prioritized improvement plan for the repository.

---

## High-level overview

The project is composed of two main application stacks and a sensor processing pipeline:

- Frontend: Vite + React app built and served with Nginx (container `frontend`).
- Backend: FastAPI monolith providing the main application (`backend/app/main.py`).
- Sensor pipeline: lightweight producer/consumer pair plus a small sensor API (under `services/`) that reads/writes the Postgres DB and exchanges messages via RabbitMQ.
- Infrastructure: PostgreSQL (data), RabbitMQ (messaging), Docker Compose orchestration, one bridge network and a persistent volume for Postgres.

The repository layout used by this document:

- `docker-compose.yml` — top-level orchestration (containers: `postgres`, `rabbitmq`, `producer`, `consumer`, `sensor-api`, `backend`, `frontend`).
- `backend/` — FastAPI backend, Dockerfile, requirements and application code under `backend/app`.
- `services/` — small standalone Python services: `api.py`, `producer.py`, `consumer.py`, and `config.py`.
- `frontend/` — Vite + React SPA and `frontend/Dockerfile`.
- `db/init.sql` — SQL initialization script applied by the Postgres container.
- `services` and `backend` share a single docker network defined in `docker-compose.yml`.

## Architecture diagram

```mermaid
flowchart LR
  Browser[Browser / User]

  subgraph DockerCompose
    direction TB
    Frontend[Frontend (Nginx)\n(frontend - port 80 -> host 3000)]
    Backend[Backend FastAPI\n(backend/app/main.py - uvicorn:8000 -> host 8001)]
    SensorAPI[Sensor API (services/api.py)\n(uvicorn:8000 -> host 8000)]
    Producer[Producer (services/producer.py)]
    Consumer[Consumer (services/consumer.py)]
    RabbitMQ[(RabbitMQ)\n(port 5672, management 15672)]
    Postgres[(Postgres)\n(port 5432)]
  end

  Browser -->|HTTP| Frontend
  Frontend -->|API calls (REST)| Backend
  Frontend -->|Optional sensor API| SensorAPI
  Backend -->|SQLAlchemy Async| Postgres
  SensorAPI -->|psycopg2 (blocking)| Postgres
  Producer -->|reads transformers| Postgres
  Producer -->|publishes readings| RabbitMQ
  Consumer -->|consumes readings| RabbitMQ
  Consumer -->|batch insert| Postgres
  Backend -->|simulator/internals| Postgres
```

Notes:

- The `producer` is a process that queries the transformers table and publishes simulated readings to the RabbitMQ queue `sensor_readings`.
- The `consumer` is a separate process that reads from that queue in batches and inserts sensor readings into the Postgres `sensor_readings` table.
- `sensor-api` provides a small synchronous FastAPI front-facing service that uses `psycopg2` connection pooling for simple read endpoints.
- The main `backend` provides the UI-related APIs and optional built-in sensor simulator (`app.services.sensor_simulator`) which writes directly to the DB.

## Component details (paths & responsibilities)

- Frontend
  - Path: `frontend/`
  - Build: `frontend/Dockerfile` (build stage with Node, production stage serves via Nginx)
  - Dev: `npm run dev` (Vite dev server)
  - Production: built artifacts served by Nginx container

- Backend (FastAPI)
  - Entry: `backend/app/main.py` — creates app, mounts static, registers routers, launches built-in simulator when enabled
  - Config: `backend/app/core/config.py` (Pydantic settings, default uses `.env` in `backend/` for docker-compose)
  - Database: `backend/app/core/database.py` (SQLAlchemy Async engine + sessionmaker)
  - Seed: `backend/app/seed.py` (seed dataset used for local/demo)
  - Dockerfile: `backend/Dockerfile` (exposes 8000, installs `backend/requirements.txt`)

- Sensor API (Lightweight)
  - Entry: `services/api.py` (FastAPI) — uses `services/config.py` for settings and `psycopg2` connection pooling
  - Purpose: small, synchronous API for listing transformers and readings (used by some clients or internal tools)

- Producer & Consumer
  - Files: `services/producer.py` and `services/consumer.py`
  - Producer: reads transformer rows from DB and publishes JSON messages to RabbitMQ queue `sensor_readings`.
  - Consumer: consumes messages (batching controlled by `CONSUMER_BATCH_SIZE`), inserts into `sensor_readings` with `execute_batch`.
  - Both are built into the root image (root `Dockerfile` copies `services/` into the image and runs specific commands).

- Database initialization
  - File: `db/init.sql` — used by the Postgres container to create tables and seed fallback transformer rows.
  - For richer demo data use backend `app.seed` (`python -m app.seed`).

## Connectivity & ports (docker-compose defaults)

- Host -> Container mapping (as defined in `docker-compose.yml`):
  - Postgres: `5432:5432`
  - RabbitMQ: `5672:5672` (AMQP), `15672:15672` (management UI)
  - sensor-api: `8000:8000` (container 8000)
  - backend: `8001:8000` (container 8000 exposed as host 8001)
  - frontend: `3000:80` (Nginx serves frontend at host 3000)

All containers run on a single bridge network `tms-network`, so containers refer to each other by service name (`postgres`, `rabbitmq`, etc.).

## Data flow (step-by-step)

1. On startup the `postgres` server runs `db/init.sql` to ensure base tables exist.
2. The `producer` connects to Postgres, queries `transformers`, and publishes simulated readings to the RabbitMQ queue `sensor_readings`.
3. The `consumer` reads messages from `sensor_readings`, batches them, and inserts into `sensor_readings` table in Postgres.
4. The `backend` and `sensor-api` read from Postgres to serve dashboards and API endpoints for transformers, sensor readings, alerts, etc.
5. The `backend` can optionally run a builtin simulator (`DISABLE_BUILTIN_SIMULATOR=false`) that writes simulated readings directly into the DB.

## Development setup (local, non-container)

1. Backend (virtualenv)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy .env.example .env    # optional; repo defaults to sqlite
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

2. Frontend (dev server)

```bash
cd frontend
npm install
npm run dev
# Default Vite dev port is 5173
```

3. Run sensor services locally (optional)

```bash
# from repository root
python -m services.api        # sensor-api on configured API_PORT
python services/producer.py   # starts the producer
python services/consumer.py   # starts the consumer
```

Notes:

- The backend `Settings` now prefer Postgres by default. The app reads Postgres connection details from the root `.env` (or uses an explicit `DATABASE_URL` if set). The legacy `tms.db` SQLite file is not used by default when running via Docker Compose.
- If you use Docker Compose for development, use the compose file: `docker compose up --build -d`.

### Environment files

Active env files in this repository:

- Root `.env`: central infra and pipeline configuration (Postgres, RabbitMQ, service knobs). All Docker Compose services load this file.
- `backend/.env`: backend-specific secrets and runtime overrides (JWT secret, debug flags). Use this only for backend-only overrides; prefer keeping DB credentials in the root `.env`.
- `frontend/.env`: frontend/Vite build and runtime variables (`VITE_API_BASE_URL`).

Other `.env` variants have been converted to `.example` files. To switch environments (local ↔ production), edit the root `.env` values or provide a `DATABASE_URL` in `backend/.env` to override on a per-backend basis.

## Production considerations

This repository is ready for containerized deployments but requires the following for production readiness:

- Secrets & config
  - Do not store secrets in repo; use environment variables or a secret manager. Replace `.env` with orchestrator secrets.
- Database
  - Use managed Postgres or provision a production Postgres server; enable backups and point `DATABASE_URL` at it.
  - Use Alembic for deterministic schema migrations instead of ad-hoc `Base.metadata.create_all`.
- Messaging
  - Use a RabbitMQ cluster or managed service for high throughput and HA.
  - Add Dead Letter Exchanges (DLX) for poison-message handling.
- Scaling
  - Run multiple `consumer` workers for high ingestion throughput; consider partitioning/consumer groups.
  - Run multiple `backend` replicas behind a load balancer (Uvicorn with Gunicorn or Uvicorn workers via `gunicorn -k uvicorn.workers.UvicornWorker`).
- Networking & TLS
  - Terminate TLS at ingress (ALB / Traefik / Nginx) and route to internal services via mTLS if needed.
- Observability
  - Add metrics (Prometheus) / traces (OpenTelemetry) / central logging (ELK / Loki).
- Storage & retention
  - Partition or shard `sensor_readings` by time and implement retention/archival for historical data.

## Health checks & readiness

- `postgres` and `rabbitmq` containers include healthchecks in `docker-compose.yml` (used by `depends_on` with `condition: service_healthy`).
- Uvicorn services expose `/health` endpoints (`backend` and `sensor-api`) used by load balancers to verify readiness.

## Improvement plan (prioritized)

These are recommended changes ordered by priority (short → long term):

1. Critical: add schema migrations with Alembic and integrate migration step into startup/deploy.
2. Critical: add `.env.example` and document all required environment variables. Add validation for missing/invalid envs.
3. High: move blocking DB clients in `services/api.py` to async or isolate them behind a small API service (or run them in a limited concurrency worker pool) for scale.
4. High: implement DLQ / retry / idempotency in `consumer` to avoid data duplication on failures.
5. High: add CI pipeline (lint, unit tests, build images) and container image scans.
6. Medium: provide Helm manifests / k8s Deployment examples for production.
7. Medium: add monitoring (Prometheus metrics + Grafana dashboards) and request tracing (OpenTelemetry).
8. Medium: add backup/restore playbooks and automated DB backups.
9. Low: improve frontend dev ergonomics (proxy to API, env docs) and auth flows (SAML/SSO support).
10. Performance/Scale: partition/rollup `sensor_readings`, index common query patterns, and consider a time-series DB for very high-frequency telemetry.

## Quick troubleshooting

- Container doesn't start: `docker compose logs <service>` and inspect healthcheck failures.
- Postgres connection refused: ensure `POSTGRES_HOST` and `DATABASE_URL` are correct and the host port isn't already bound.
- RabbitMQ connection errors: check credentials in `.env` and management UI at `http://localhost:15672`.
- Producer publishes but no DB rows: confirm `consumer` is running and its `CONSUMER_BATCH_SIZE` / timeout settings.

## Files to inspect (quick links)

- Compose & orchestration: `docker-compose.yml`
- Backend entrypoint: `backend/app/main.py`
- Backend config: `backend/app/core/config.py`
- Backend seed script: `backend/app/seed.py`
- Postgres init SQL: `db/init.sql`
- Sensor services: `services/api.py`, `services/producer.py`, `services/consumer.py`, `services/config.py`

---

If you'd like, I can:

- open a PR with these docs and a small `.env.example` and `docker-compose.override.yml` for local development, or
- generate a Helm chart / k8s manifests for a production deployment.

Tell me which follow-up you'd prefer and I'll continue.
