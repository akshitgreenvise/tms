import json
import logging
import time
from datetime import datetime, timezone

import pika
import psycopg2
from psycopg2 import pool
from psycopg2.extras import execute_batch, RealDictCursor

from services.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [CONSUMER] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


class Consumer:
    def __init__(self) -> None:
        self.connection = None
        self.channel = None
        self.batch: list[tuple] = []
        self.delivery_tags: list[int] = []
        self.last_flush = time.time()
        self.pool = pool.SimpleConnectionPool(
            1,
            10,
            dsn=settings.database_url,
        )

    def connect(self) -> None:
        for attempt in range(1, 11):
            try:
                parameters = pika.URLParameters(settings.rabbitmq_url)
                self.connection = pika.BlockingConnection(parameters)
                self.channel = self.connection.channel()
                self.channel.queue_declare(queue=settings.RABBITMQ_QUEUE, durable=True)
                self.channel.basic_qos(prefetch_count=settings.CONSUMER_BATCH_SIZE)
                logging.info("Connected to RabbitMQ on attempt %d", attempt)
                return
            except Exception as exc:
                logging.warning("RabbitMQ connection failed on attempt %d: %s", attempt, exc)
                time.sleep(5)
        raise RuntimeError("Unable to connect to RabbitMQ after 10 attempts")

    def parse_message(self, body: bytes) -> tuple:
        payload = json.loads(body)
        timestamp = payload.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = timestamp.replace("Z", "+00:00")
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except ValueError:
                timestamp = datetime.now(timezone.utc)
        return (
            payload.get("transformer_id"),
            payload.get("sensor_type"),
            payload.get("value"),
            payload.get("unit"),
            timestamp,
        )

    def on_message(self, ch: pika.adapters.blocking_connection.BlockingChannel, method: pika.spec.Basic.Deliver, properties: pika.spec.BasicProperties, body: bytes) -> None:
        try:
            record = self.parse_message(body)
            self.batch.append(record)
            self.delivery_tags.append(method.delivery_tag)
            logging.info("Queued message for transformer_id=%s sensor_type=%s", record[0], record[1])
            if len(self.batch) >= settings.CONSUMER_BATCH_SIZE:
                self.flush_batch(ch)
        except Exception as exc:
            logging.exception("Failed to parse message, requeuing: %s", exc)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    def flush_batch(self, ch: pika.adapters.blocking_connection.BlockingChannel) -> None:
        if not self.batch:
            return

        connection = None
        cursor = None
        try:
            connection = self.pool.getconn()
            cursor = connection.cursor()
            execute_batch(
                cursor,
                """
                    INSERT INTO sensor_readings (transformer_id, sensor_type, value, unit, timestamp)
                    VALUES (%s, %s, %s, %s, %s)
                """,
                self.batch,
                page_size=100,
            )
            connection.commit()
            for tag in self.delivery_tags:
                ch.basic_ack(delivery_tag=tag)
            logging.info("Flushed %d readings into the database", len(self.batch))
            self.batch.clear()
            self.delivery_tags.clear()
            self.last_flush = time.time()
        except Exception as exc:
            logging.exception("Database insert failed, requeuing batch: %s", exc)
            if connection:
                connection.rollback()
            for tag in self.delivery_tags:
                ch.basic_nack(delivery_tag=tag, requeue=True)
            self.batch.clear()
            self.delivery_tags.clear()
            self.last_flush = time.time()
        finally:
            if cursor:
                cursor.close()
            if connection:
                self.pool.putconn(connection)

    def run(self) -> None:
        self.connect()
        self.channel.basic_consume(queue=settings.RABBITMQ_QUEUE, on_message_callback=self.on_message, auto_ack=False)
        logging.info("Started consuming from queue %s", settings.RABBITMQ_QUEUE)

        try:
            while True:
                self.connection.process_data_events(time_limit=1)
                elapsed = time.time() - self.last_flush
                if self.batch and elapsed >= settings.CONSUMER_BATCH_TIMEOUT:
                    logging.info("Batch timeout reached, flushing %d messages", len(self.batch))
                    self.flush_batch(self.channel)
        except KeyboardInterrupt:
            logging.info("Consumer shutdown requested by user")
            if self.batch:
                self.flush_batch(self.channel)
        finally:
            try:
                if self.connection and not self.connection.is_closed:
                    self.connection.close()
            except Exception:
                pass
            if self.pool:
                self.pool.closeall()


if __name__ == "__main__":
    Consumer().run()
