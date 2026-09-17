import logging
from fastapi import WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import get_settings
from app.modules.notification.NotificationWsManager import manager
from app.modules.auth.AuthService import AuthService

logger = logging.getLogger(__name__)
settings = get_settings()


async def get_user_from_token(token: str, db: Session):
    auth_service = AuthService()
    try:
        user = auth_service.get_current_user(db, token)
        return user
    except Exception as ex:
        logger.warning(f"[WS] auth failed: {ex}")
        return None


async def websocket_endpoint(websocket: WebSocket, token: str = Query(None)):
    # token via query param ?token=xxx (WS cannot send Authorization header)
    db_gen = get_db()
    db = next(db_gen)
    try:
        if not token:
            await websocket.close(code=1008)
            return
        user = await get_user_from_token(token, db)
        if not user or not user.is_active:
            await websocket.close(code=1008)
            return
        await manager.connect(user.id, websocket)
        # Send initial unread count
        try:
            from app.modules.notification.NotificationService import NotificationService
            svc = NotificationService()
            count = svc.get_unread_count(db, user.id)
            await websocket.send_json({"type": "connected", "unread_count": count})
        except Exception:
            pass
        # Keep connection alive, wait for client pings
        while True:
            try:
                data = await websocket.receive_text()
                # Heartbeat: client may send ping
                if data == "ping":
                    await websocket.send_text("pong")
                elif data == "pong":
                    pass
                else:
                    # echo or handle mark-read via WS optionally
                    await websocket.send_json({"type": "echo", "data": data})
            except WebSocketDisconnect:
                break
            except Exception as ex:
                logger.warning(f"[WS] receive error: {ex}")
                break
    finally:
        try:
            # need user id for disconnect
            if 'user' in locals() and user:
                manager.disconnect(user.id, websocket)
        except Exception:
            pass
        try:
            next(db_gen, None)
        except Exception:
            pass
        try:
            db.close()
        except Exception:
            pass
