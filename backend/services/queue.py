import json

from google.cloud import pubsub_v1

from config import PUBSUB_PROJECT_ID, PUBSUB_TOPIC_GENERATE, PUBSUB_TOPIC_SUBMITTED

_publisher = pubsub_v1.PublisherClient()


def _publish(topic: str, payload: dict) -> None:
    path = _publisher.topic_path(PUBSUB_PROJECT_ID, topic)
    _publisher.publish(path, json.dumps(payload).encode("utf-8")).result(timeout=10)


def publish_generate(student_id: str, quiz_date: str) -> None:
    _publish(PUBSUB_TOPIC_GENERATE, {"job": "generate", "student_id": student_id, "quiz_date": quiz_date})


def publish_submitted(student_id: str, quiz_date: str) -> None:
    _publish(PUBSUB_TOPIC_SUBMITTED, {"student_id": student_id, "quiz_date": quiz_date})


def decode_envelope(body: dict) -> dict:
    """Pub/Sub push body: {'message': {'data': base64, 'messageId': ...}}."""
    import base64
    msg = body.get("message") or {}
    raw = base64.b64decode(msg.get("data", "")).decode("utf-8")
    payload = json.loads(raw)
    payload["message_id"] = msg.get("messageId", "")
    return payload