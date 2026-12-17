
import json
from kafka import KafkaConsumer
from .database import SessionLocal
from .models import Booking

consumer = KafkaConsumer(
    "payment.completed",
    "payment.failed",
    bootstrap_servers="localhost:9092",
    group_id="hotel-booking-payment-v1",
    auto_offset_reset="earliest",
    enable_auto_commit=False,
    value_deserializer=lambda v: json.loads(v.decode("utf-8"))
)

print("Booking consumer is running", flush=True)

for message in consumer:
    event = message.value
    with SessionLocal() as db:
        booking = db.query(Booking).filter_by(
            id=event["booking_id"]
        ).with_for_update().first()

        if booking and booking.status == "PENDING":
            booking.status = (
                "CONFIRMED" if event["status"] == "COMPLETED"
                else "REJECTED"
            )
            db.commit()
            print("Booking updated:", booking.id, booking.status, flush=True)

    consumer.commit()
