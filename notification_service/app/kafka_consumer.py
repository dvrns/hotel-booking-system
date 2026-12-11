
import json
import time

from kafka import KafkaConsumer, KafkaProducer

from .database import SessionLocal
from .models import Notification


BOOTSTRAP_SERVERS = "localhost:9092"

MAX_RETRIES = 3
RETRY_DELAY = 2

# Consumer for original and retry events
consumer = KafkaConsumer(
    "room-events",
    "room-events-retry",
    bootstrap_servers=BOOTSTRAP_SERVERS,
    auto_offset_reset="earliest",
    enable_auto_commit=False,
    group_id="notification-retry-group",
    value_deserializer=lambda value: json.loads(value.decode("utf-8"))
)

# Producer for retry and DLQ events
producer = KafkaProducer(
    bootstrap_servers=BOOTSTRAP_SERVERS,
    value_serializer=lambda value: json.dumps(value).encode("utf-8")
)


def save_notification(event):
    if event.get("event_type") != "RoomReserved":
        return

    notification_text = (
        f"Room {event['room_id']} reserved from "
        f"{event['check_in']} to {event['check_out']}"
    )

    db = SessionLocal()

    try:
        notification = Notification(
            event_type=event["event_type"],
            room_id=event["room_id"],
            message=notification_text
        )

        db.add(notification)
        db.commit()

        print("Notification saved:", notification_text)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def publish_event(topic, event):
    producer.send(topic, event).get(timeout=10)
    producer.flush()


def process_event(message):
    event = message.value

    print("Received event:", event)

    retry_count = event.get("retry_count", 0)

    try:
        save_notification(event)

    except Exception as error:
        print("Processing failed:", error)

        if retry_count < MAX_RETRIES:
            retry_event = event.copy()
            retry_event["retry_count"] = retry_count + 1
            retry_event["last_error"] = str(error)

            time.sleep(RETRY_DELAY)

            publish_event("room-events-retry", retry_event)

            print(
                f"Event sent for retry "
                f"{retry_event['retry_count']}/{MAX_RETRIES}"
            )

        else:
            dlq_event = event.copy()
            dlq_event["last_error"] = str(error)

            publish_event("room-events-dlq", dlq_event)

            print("Event moved to Dead Letter Queue")

    # Commit offset only after successful processing
    # or successful publishing to retry/DLQ.
    consumer.commit()


def consume_events():
    print("Notification Service with Retry and DLQ is running...")

    for message in consumer:
        process_event(message)


if __name__ == "__main__":
    consume_events()
