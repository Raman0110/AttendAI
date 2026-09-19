import json
import logging
import uuid
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# Durable queues for async email. Declared by both producer and consumer.
EMAIL_SEND_QUEUE = "attendai.email.send"
EMAIL_DLQ_QUEUE = "attendai.email.dlq"

# Fail fast so a dead broker never stalls a request (fallback handles it).
_PUBLISH_SOCKET_TIMEOUT = 2
_PUBLISH_STACK_TIMEOUT = 3


def _connection_params():
    from app.core.config import get_settings

    import pika

    params = pika.URLParameters(get_settings().RABBITMQ_URL)
    params.socket_timeout = _PUBLISH_SOCKET_TIMEOUT
    params.stack_timeout = _PUBLISH_STACK_TIMEOUT
    params.connection_attempts = 1
    params.retry_delay = 0
    return params


def ensure_queues(channel) -> None:
    """Declare durable queues. Main queue dead-letters to the DLQ on reject without requeue."""
    channel.queue_declare(queue=EMAIL_SEND_QUEUE, durable=True, arguments={
        "x-dead-letter-exchange": "",
        "x-dead-letter-routing-key": EMAIL_DLQ_QUEUE,
    })
    channel.queue_declare(queue=EMAIL_DLQ_QUEUE, durable=True)


def publish_email_messages(messages: List[Dict[str, Any]]) -> int:
    """Publish pre-rendered email dicts. Returns count published. Raises on broker failure.

    Each message: {"to_email": str, "subject": str, "body_text": str, "kind": str}.
    A message_id is attached for traceability.
    """
    import pika

    connection = pika.BlockingConnection(_connection_params())
    try:
        channel = connection.channel()
        ensure_queues(channel)
        count = 0
        for msg in messages:
            body = dict(msg)
            body.setdefault("message_id", str(uuid.uuid4()))
            body.setdefault("attempts", 0)
            channel.basic_publish(
                exchange="",
                routing_key=EMAIL_SEND_QUEUE,
                body=json.dumps(body),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # persistent
                    content_type="application/json",
                ),
            )
            count += 1
        logger.info(f"[mq] published {count} email message(s) to {EMAIL_SEND_QUEUE}")
        return count
    finally:
        try:
            connection.close()
        except Exception:
            pass
