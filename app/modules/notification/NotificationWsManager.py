import logging
import json
from typing import Dict, Set
from uuid import UUID

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class NotificationWsManager:
    def __init__(self):
        # user_id -> set of websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._loop = None
        try:
            import asyncio
            try:
                self._loop = asyncio.get_event_loop()
            except Exception:
                self._loop = None
        except Exception:
            self._loop = None

    async def connect(self, user_id: UUID, websocket: WebSocket):
        await websocket.accept()
        # capture running loop for sync->async bridge
        try:
            import asyncio
            self._loop = asyncio.get_running_loop()
        except Exception:
            pass
        key = str(user_id)
        if key not in self.active_connections:
            self.active_connections[key] = set()
        self.active_connections[key].add(websocket)
        logger.info(f"[WS] user {key} connected. total clients for user: {len(self.active_connections[key])}")

    def disconnect(self, user_id: UUID, websocket: WebSocket):
        key = str(user_id)
        if key in self.active_connections:
            self.active_connections[key].discard(websocket)
            if not self.active_connections[key]:
                del self.active_connections[key]
        logger.info(f"[WS] user {key} disconnected")

    async def send_personal(self, user_id: UUID, message: dict):
        key = str(user_id)
        conns = self.active_connections.get(key, set()).copy()
        if not conns:
            return
        data = json.dumps(message, default=str)
        stale = []
        for ws in conns:
            try:
                await ws.send_text(data)
            except Exception as ex:
                logger.warning(f"[WS] send failed for {key}: {ex}")
                stale.append(ws)
        for ws in stale:
            self.disconnect(user_id, ws)

    async def broadcast_to_user(self, user_id: UUID, message: dict):
        await self.send_personal(user_id, message)

    async def broadcast_to_users(self, user_ids: list[UUID], message: dict):
        for uid in set(user_ids):
            await self.send_personal(uid, message)

    def sync_broadcast(self, user_id: UUID, message: dict):
        """Thread-safe sync wrapper for use inside sync services (AttendanceService, LeaveService). Works even when called from sync threadpool."""
        try:
            import asyncio
            payload = message
            # Try to use captured loop
            loop = self._loop
            if loop is not None and loop.is_running():
                # schedule on running loop
                asyncio.run_coroutine_threadsafe(self.broadcast_to_user(user_id, payload), loop)
                return True
            # Fallback: try get_running_loop
            try:
                running = asyncio.get_running_loop()
                if running.is_running():
                    running.create_task(self.broadcast_to_user(user_id, payload))
                    return True
            except RuntimeError:
                pass
            # Last fallback: create new loop and run (may not deliver to WS bound to other loop, but try)
            try:
                asyncio.run(self.broadcast_to_user(user_id, payload))
                return True
            except Exception as ex:
                logger.debug(f"[WS] sync_broadcast fallback failed: {ex}")
                return False
        except Exception as ex:
            logger.debug(f"[WS] sync_broadcast failed: {ex}")
            return False

    def sync_broadcast_bulk(self, user_ids: list[UUID], message: dict):
        for uid in set(user_ids):
            self.sync_broadcast(uid, message)


manager = NotificationWsManager()
