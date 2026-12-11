import json
from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda value: json.dumps(value).encode("utf-8")
)


def publish_event(topic: str, event: dict):
    producer.send(topic, event)
    producer.flush()
    print(f"Event sent to Kafka: {event}")