import json
import logging
import random
import time
from datetime import datetime, timezone

import pika
import psycopg2
from psycopg2.extras import RealDictCursor

from services.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PRODUCER] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def get_rabbit_connection() -> pika.BlockingConnection:
    for attempt in range(1, 11):
        try:
            parameters = pika.URLParameters(settings.rabbitmq_url)
            connection = pika.BlockingConnection(parameters)
            logging.info("Connected to RabbitMQ on attempt %d", attempt)
            return connection
        except Exception as exc:
            logging.warning("RabbitMQ connection failed on attempt %d: %s", attempt, exc)
            time.sleep(5)
    raise RuntimeError("Unable to connect to RabbitMQ after 10 attempts")


def get_transformers() -> list[dict]:
    with psycopg2.connect(settings.database_url) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT id, unit_id, name, status FROM transformers ORDER BY id"
            )
            return cursor.fetchall()


def build_reading(transformer: dict, sensor_type: str) -> dict:
    if sensor_type == "temperature":
        value = round(random.uniform(40, 90), 1)
        unit = "°C"
    elif sensor_type == "voltage":
        value = round(random.uniform(11000, 11500), 1)
        unit = "V"
    elif sensor_type == "current":
        value = round(random.uniform(50, 200), 1)
        unit = "A"
    elif sensor_type == "oil_level":
        value = round(random.uniform(80, 100), 1)
        unit = "%"
    else:
        value = 0.0
        unit = "unknown"

    return {
        "transformer_id": transformer["id"],
        "unit_id": transformer.get("unit_id"),
        "transformer_name": transformer.get("name"),
        "sensor_type": sensor_type,
        "value": value,
        "unit": unit,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    if not settings.SIMULATE_SENSORS:
        logging.info("Sensor simulation is disabled. No active simulated producer is configured.")
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            logging.info("Producer shutdown requested by user")
        return

    connection = get_rabbit_connection()
    channel = connection.channel()
    channel.queue_declare(queue=settings.RABBITMQ_QUEUE, durable=True)

    try:
        while True:
            transformers = get_transformers()
            if not transformers:
                logging.warning("No transformers found in database. Sleeping before retry.")
                time.sleep(settings.PRODUCER_INTERVAL)
                continue

            for transformer in transformers:
                for sensor_type in ("temperature", "voltage", "current", "oil_level"):
                    reading = build_reading(transformer, sensor_type)
                    channel.basic_publish(
                        exchange="",
                        routing_key=settings.RABBITMQ_QUEUE,
                        body=json.dumps(reading).encode("utf-8"),
                        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
                    )
                    logging.info(
                        "Published reading for transformer %s: %s",
                        transformer.get("unit_id") or transformer["id"],
                        reading,
                    )

            time.sleep(settings.PRODUCER_INTERVAL)
    except KeyboardInterrupt:
        logging.info("Producer shutdown requested by user")
    finally:
        try:
            connection.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
