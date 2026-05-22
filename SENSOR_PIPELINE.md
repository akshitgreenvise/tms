# Sensor Data Pipeline

## Architecture

Sensors → RabbitMQ Queue → Consumer Service → PostgreSQL Database → API Service

- `producer` publishes JSON sensor readings into RabbitMQ
- `consumer` batches messages and writes them into PostgreSQL
- `api` serves transformer and reading queries independently from the existing backend
- The existing `backend` application remains unchanged and can run separately

## Local development quick start

1. Copy the environment file if needed:
   ```bash
   copy .env.example .env
   ```
2. Confirm `SIMULATE_SENSORS=true` for local development. In production, set this to `false` when live sensor connectivity is available.
3. Start all services:
   ```bash
   docker-compose up -d
   ```
3. View service status:
   ```bash
   docker-compose ps
   ```
4. Open interfaces:
   - API: http://localhost:8000
   - RabbitMQ UI: http://localhost:15672

## Log access

- Producer logs: `docker-compose logs -f producer`
- Consumer logs: `docker-compose logs -f consumer`
- API logs: `docker-compose logs -f api`
- RabbitMQ logs: `docker-compose logs -f rabbitmq`
- PostgreSQL logs: `docker-compose logs -f postgres`

## Stop services

```bash
docker-compose down
```

## Cloud deployment

1. Copy the cloud template:
   ```bash
   copy .env.cloud .env
   ```
2. Update `.env` with your real AWS RDS and RabbitMQ endpoint values.
3. Deploy the services using your container platform.
   - The same code works in cloud if env vars are updated.
   - No code changes are required when moving from local to cloud.

## What to verify

- `docker-compose up -d` starts all 5 services successfully
- API endpoint at `http://localhost:8000/transformers` returns transformer records
- API endpoint at `http://localhost:8000/readings/{transformer_id}` returns recent sensor readings
- RabbitMQ UI shows a durable queue named `sensor_readings`
- The existing backend can still be started independently from `backend/`

## Troubleshooting

- If RabbitMQ fails to connect, verify `.env` values and service host names.
- If PostgreSQL schema is missing, make sure `db/init.sql` is mounted into `/docker-entrypoint-initdb.d/init.sql`.
- If readings do not appear, confirm the consumer is running and not failing to insert batches.
- If the legacy backend’s simulator should be disabled while using the new pipeline, set `DISABLE_BUILTIN_SIMULATOR=true` in `.env`.
