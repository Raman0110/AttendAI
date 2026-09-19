"""Async email consumer worker (RabbitMQ -> SMTP).

Run from the Backend/AttendAI directory (second terminal for demos)::

    python -m app.workers.email_consumer

Re-queue everything currently sitting in the DLQ (after fixing Email Settings)::

    python -m app.workers.email_consumer --requeue-dlq

Policy (matches the app's email rules):
- invalid address format / SMTPRecipientsRefused (550) -> ack + warning log
  (bad addresses are *ignored*, never retried, never DLQ'd)
- connection / timeout / network errors, attempts < 3 -> republish with
  attempts+1 after a short backoff, then ack the original
- attempts exhausted OR auth/sender config errors -> DLQ + error log
"""

import argparse
import asyncio
import json
import logging
import re
import smtplib
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("email-consumer")

from app.core.config import get_settings
from app.core.mq import EMAIL_SEND_QUEUE, EMAIL_DLQ_QUEUE

MAX_ATTEMPTS = 3
BACKOFF_SECONDS = (10, 60, 300)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Shared SMTP connection reused across messages (major speedup vs reconnect
# per email). Guarded by a lock; rebuilt automatically when stale or when
# Email Settings change. Never blocks the event loop (used via to_thread).
import threading as _threading

_smtp_lock = _threading.RLock()
_smtp_server = None
_smtp_config_key = None


def _config_key(client) -> tuple:
    # Use public .config property if available, fallback to private _config for backwards compat
    cfg = getattr(client, "config", None) or getattr(client, "_config", None)
    if cfg is None:
        return (None, None, None, None)
    return (cfg.server, cfg.port, cfg.username, cfg.sender_email)


def _close_shared_server() -> None:
    global _smtp_server, _smtp_config_key
    try:
        if _smtp_server is not None:
            _smtp_server.quit()
    except Exception:
        pass
    _smtp_server = None
    _smtp_config_key = None


def _smtp_send(to_email: str, subject: str, body_text: str) -> None:
    """Send one email, reusing a shared SMTP connection (own DB session for settings)."""
    global _smtp_server, _smtp_config_key
    from email.message import EmailMessage

    from app.core.database import SessionLocal
    from app.modules.email_setting.EmailSettingService import EmailSettingService

    db = SessionLocal()
    try:
        service = EmailSettingService()
        setting = service._ensure_singleton(db)
        service._assert_configured(setting)
        client = service._to_client(setting)

        msg = EmailMessage()
        msg["From"] = f"{client._config.sender_name} <{client._config.sender_email}>"
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body_text or "")

        with _smtp_lock:
            try:
                if _smtp_server is None or _smtp_config_key != _config_key(client):
                    _close_shared_server()
                    _smtp_server = client._connect()
                    _smtp_config_key = _config_key(client)
                try:
                    _smtp_server.send_message(msg)
                    return
                except (smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError, OSError,
                        smtplib.SMTPConnectError) as ex:
                    # Stale connection: reconnect once and retry the send
                    logger.warning(f"[worker] shared SMTP connection stale ({ex}); reconnecting once")
                    _close_shared_server()
                    _smtp_server = client._connect()
                    _smtp_config_key = _config_key(client)
                    try:
                        _smtp_server.send_message(msg)
                        return
                    except Exception as ex2:
                        _close_shared_server()
                        raise
            except Exception:
                _close_shared_server()
                raise
    finally:
        try:
            db.close()
        except Exception:
            pass


def _classify_error(ex: Exception) -> str:
    """Return 'transient', 'permanent', or 'ignored'."""
    if isinstance(ex, smtplib.SMTPRecipientsRefused):
        return "ignored"
    if isinstance(ex, (smtplib.SMTPAuthenticationError, smtplib.SMTPSenderRefused, smtplib.SMTPDataError)):
        # SMTPDataError is typically permanent (spam/content filter) not transient network; treat as permanent to avoid 3 retries
        # unless message explicitly says temporary
        msg = str(ex).lower()
        if isinstance(ex, smtplib.SMTPDataError) and any(k in msg for k in ["temporary", "try again", "4."]):
            return "transient"
        return "permanent"
    if isinstance(
        ex,
        (
            smtplib.SMTPServerDisconnected,
            smtplib.SMTPConnectError,
            ConnectionError,
            TimeoutError,
            OSError,
        ),
    ):
        return "transient"
    # e.g. BadRequestException("Email settings are not configured") -> permanent
    msg = str(ex).lower()
    if "not configured" in msg or "authentication failed" in msg:
        return "permanent"
    return "transient"


async def _handle_message(channel, message) -> None:
    import aio_pika

    try:
        payload = json.loads(message.body.decode("utf-8"))
    except Exception as ex:
        logger.error(f"[worker] unparseable message, DLQ-ing: {ex}")
        await channel.default_exchange.publish(
            aio_pika.Message(body=message.body, delivery_mode=2,
                             headers={"dlq_reason": f"unparseable: {ex}"}),
            routing_key=EMAIL_DLQ_QUEUE,
        )
        await message.ack()
        return

    to_email = (payload.get("to_email") or "").strip()
    subject = payload.get("subject") or "(no subject)"
    body_text = payload.get("body_text") or ""
    kind = payload.get("kind") or "generic"
    attempts = int(payload.get("attempts") or 0)
    mid = payload.get("message_id") or "?"

    # Policy: ignore bad addresses (same rule as the old sync path)
    if not to_email or not _EMAIL_RE.match(to_email):
        logger.warning(f"[worker] [{mid}] invalid address ignored: {to_email!r}")
        await message.ack()
        return

    try:
        # pika client is sync; run in a thread so the loop stays responsive
        await asyncio.to_thread(_smtp_send, to_email, subject, body_text)
        logger.info(f"[worker] [{mid}] sent {kind} email to {to_email}")
        await message.ack()
        return
    except Exception as ex:
        category = _classify_error(ex)

    if category == "ignored":
        logger.warning(f"[worker] [{mid}] recipient refused, ignored: {to_email} ({ex})")
        await message.ack()
        return

    if category == "permanent" or attempts + 1 >= MAX_ATTEMPTS:
        reason = f"{type(ex).__name__}: {ex} (attempts={attempts + 1})"
        logger.error(f"[worker] [{mid}] DLQ-ing email to {to_email}: {reason}")
        payload["attempts"] = attempts + 1
        payload["dlq_reason"] = reason
        await channel.default_exchange.publish(
            aio_pika.Message(body=json.dumps(payload).encode("utf-8"),
                             delivery_mode=2,
                             headers={"dlq_reason": reason}),
            routing_key=EMAIL_DLQ_QUEUE,
        )
        await message.ack()
        if category == "permanent":
            logger.error("[worker] SMTP config/auth failure — fix Email Settings, then re-run with --requeue-dlq")
        return

    # Transient: backoff, republish with bumped attempts, ack original
    # Use background delayed republish to avoid HOL blocking (prefetch_count=1 would stall whole consumer)
    backoff = BACKOFF_SECONDS[min(attempts, len(BACKOFF_SECONDS) - 1)]
    logger.warning(f"[worker] [{mid}] transient failure for {to_email} ({ex}); retry {attempts + 1}/{MAX_ATTEMPTS} in {backoff}s")
    payload["attempts"] = attempts + 1
    # Ack original immediately, schedule republish after backoff in background
    await message.ack()
    async def _delayed_republish(ch, pl, delay, mid_inner=mid):
        try:
            await asyncio.sleep(delay)
            await ch.default_exchange.publish(
                aio_pika.Message(body=json.dumps(pl).encode("utf-8"), delivery_mode=2),
                routing_key=EMAIL_SEND_QUEUE,
            )
            logger.info(f"[worker] [{mid_inner}] republished for retry after {delay}s")
        except Exception as e2:
            logger.error(f"[worker] [{mid_inner}] delayed republish failed: {e2}")
    asyncio.create_task(_delayed_republish(channel, payload, backoff))
    return


async def _consume() -> None:
    import aio_pika

    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    try:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        # declare via sync helper shapes (durable + DLX); aio-pika declare mirrors it
        queue = await channel.declare_queue(
            EMAIL_SEND_QUEUE,
            durable=True,
            arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": EMAIL_DLQ_QUEUE},
        )
        await channel.declare_queue(EMAIL_DLQ_QUEUE, durable=True)
        logger.info(f"[worker] listening on {EMAIL_SEND_QUEUE} (broker {settings.RABBITMQ_URL}) — Ctrl+C to stop")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                # Manual ack handling inside _handle_message; avoid message.process to prevent double-ack
                try:
                    await _handle_message(channel, message)
                except Exception as e:
                    logger.error(f"[worker] unhandled error in _handle_message: {e}", exc_info=True)
                    try:
                        await message.nack(requeue=False)
                    except Exception:
                        pass
    finally:
        await connection.close()


async def _requeue_dlq() -> int:
    import aio_pika

    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    try:
        channel = await connection.channel()
        await channel.declare_queue(EMAIL_DLQ_QUEUE, durable=True)
        await channel.declare_queue(
            EMAIL_SEND_QUEUE,
            durable=True,
            arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": EMAIL_DLQ_QUEUE},
        )
        moved = 0
        while True:
            msg = await channel.basic_get(EMAIL_DLQ_QUEUE, no_ack=False)
            if msg is None:
                break
            try:
                payload = json.loads(msg.body.decode("utf-8"))
            except Exception:
                await msg.ack()
                continue
            payload["attempts"] = 0
            payload.pop("dlq_reason", None)
            await channel.default_exchange.publish(
                aio_pika.Message(body=json.dumps(payload).encode("utf-8"), delivery_mode=2),
                routing_key=EMAIL_SEND_QUEUE,
            )
            await msg.ack()
            moved += 1
        logger.info(f"[worker] re-queued {moved} message(s) from DLQ")
        return moved
    finally:
        await connection.close()


async def _rescue_orphans() -> int:
    """Move DLQ messages that have NO dlq_reason back to the send queue.

    Those are infrastructure victims (e.g. in-flight during a backend restart),
    not real delivery failures (which always carry attempts+dlq_reason). Runs
    once at worker startup so restarts are self-healing.
    """
    import aio_pika

    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    try:
        channel = await connection.channel()
        await channel.declare_queue(EMAIL_DLQ_QUEUE, durable=True)
        await channel.declare_queue(
            EMAIL_SEND_QUEUE,
            durable=True,
            arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": EMAIL_DLQ_QUEUE},
        )
        # Process DLQ in streaming batches to avoid OOM on large DLQ (e.g. 100k)
        # orphans (no dlq_reason = restart victims) -> send queue, attempts reset;
        # real failures keep their dlq_reason and go back to the DLQ untouched.
        rescued = 0
        processed = 0
        while True:
            msg = await channel.basic_get(EMAIL_DLQ_QUEUE, no_ack=False)
            if msg is None:
                break
            try:
                payload = json.loads(msg.body.decode("utf-8"))
            except Exception:
                await msg.ack()  # unparseable: drop (already logged at DLQ time)
                continue
            await msg.ack()
            if payload.get("dlq_reason"):
                await channel.default_exchange.publish(
                    aio_pika.Message(body=json.dumps(payload).encode("utf-8"), delivery_mode=2,
                                     headers={"dlq_reason": payload["dlq_reason"]}),
                    routing_key=EMAIL_DLQ_QUEUE,
                )
            else:
                payload["attempts"] = 0
                payload.pop("dlq_reason", None)
                await channel.default_exchange.publish(
                    aio_pika.Message(body=json.dumps(payload).encode("utf-8"), delivery_mode=2),
                    routing_key=EMAIL_SEND_QUEUE,
                )
                rescued += 1
            processed += 1
            # Yield control every 100 messages to avoid blocking
            if processed % 100 == 0:
                await asyncio.sleep(0)
        if rescued > 0:
            logger.info(f"[worker] rescued {rescued} orphaned DLQ message(s) back to send queue (processed {processed})")
        return rescued
    finally:
        await connection.close()


async def run_forever(stop_event=None) -> None:
    """Embedded mode: consume until cancelled (lifespan shutdown) or stop_event set.

    Reconnects with backoff if the broker drops. Safe to run inside the web
    process — SMTP work happens in threads, the event loop stays responsive.
    """
    import asyncio as _asyncio

    try:
        await _rescue_orphans()
    except _asyncio.CancelledError:
        raise
    except Exception as ex:
        logger.warning(f"[worker] orphan rescue skipped: {ex}")
    delay = 2.0
    while True:
        if stop_event is not None and stop_event.is_set():
            return
        try:
            await _consume()
            return  # clean exit path (shouldn't normally return)
        except _asyncio.CancelledError:
            raise
        except Exception as ex:
            logger.error(f"[worker] connection lost ({ex}); retrying in {delay:.0f}s")
            slept = 0.0
            while slept < delay:
                if stop_event is not None and stop_event.is_set():
                    return
                await _asyncio.sleep(min(0.5, delay - slept))
                slept += 0.5
            delay = min(delay * 2, 30.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="AttendAI async email worker")
    parser.add_argument("--requeue-dlq", action="store_true", help="move all DLQ messages back to the send queue and exit")
    args = parser.parse_args()
    try:
        if args.requeue_dlq:
            moved = asyncio.run(_requeue_dlq())
            print(f"Re-queued {moved} message(s).")
        else:
            asyncio.run(_consume())
    except KeyboardInterrupt:
        print("Worker stopped.")


if __name__ == "__main__":
    sys.exit(main())
