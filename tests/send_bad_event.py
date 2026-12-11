
import json
from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda value: json.dumps(value).encode("utf-8")
)

bad_event = {
    "event_type": "RoomReserved",
    # room_id intentionally missing
    "check_in": "2027-03-10",
    "check_out": "2027-03-12",
    "status": "booked"
}

producer.send("room-events", bad_event).get(timeout=10)
producer.flush()
producer.close()

print("Test event sent successfully!")
