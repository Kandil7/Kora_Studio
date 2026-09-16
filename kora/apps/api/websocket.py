"""WebSocket manager for real-time dashboard updates.

Provides:
- Connection management for multiple clients
- Episode progress broadcast
- System status push
- Heartbeat/ping-pong keepalive
"""

from __future__ import annotations

import asyncio
import json
import time
from enum import StrEnum

from fastapi import WebSocket
from pydantic import BaseModel, Field


class MessageType(StrEnum):
    """WebSocket message types."""

    PING = "ping"
    PONG = "pong"
    EPISODE_PROGRESS = "episode_progress"
    BATCH_PROGRESS = "batch_progress"
    SYSTEM_STATUS = "system_status"
    QC_RESULT = "qc_result"
    ERROR = "error"
    SUBSCRIBE = "subscribe"
    UNSUBSCRIBE = "unsubscribe"


class WSMessage(BaseModel):
    """WebSocket message envelope."""

    type: MessageType
    data: dict = Field(default_factory=dict)
    timestamp: float = 0.0

    def model_post_init(self, __context: object) -> None:
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    def to_json(self) -> str:
        return self.model_dump_json()


class ConnectionManager:
    """Manages WebSocket connections and broadcasts messages.

    Usage:
        manager = ConnectionManager()
        # In WebSocket endpoint:
        manager.connect(websocket)
        try:
            while True:
                data = await websocket.receive_text()
                manager.handle_message(websocket, data)
        finally:
            manager.disconnect(websocket)
    """

    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}
        self._subscriptions: dict[str, set[str]] = {}

    async def connect(self, websocket: WebSocket) -> str:
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        conn_id = f"conn_{int(time.time() * 1000)}_{len(self._connections)}"
        self._connections[conn_id] = websocket
        self._subscriptions[conn_id] = set()
        return conn_id

    def disconnect(self, conn_id: str) -> None:
        """Remove a WebSocket connection."""
        self._connections.pop(conn_id, None)
        self._subscriptions.pop(conn_id, None)

    def handle_message(self, conn_id: str, raw: str) -> None:
        """Process an incoming WebSocket message."""
        try:
            msg = WSMessage.model_validate_json(raw)
        except Exception:
            return

        if msg.type == MessageType.SUBSCRIBE:
            topic = msg.data.get("topic", "")
            if topic and conn_id in self._subscriptions:
                self._subscriptions[conn_id].add(topic)
        elif msg.type == MessageType.UNSUBSCRIBE:
            topic = msg.data.get("topic", "")
            if topic and conn_id in self._subscriptions:
                self._subscriptions[conn_id].discard(topic)
        elif msg.type == MessageType.PING:
            self._send_to(conn_id, WSMessage(type=MessageType.PONG))

    def _send_to(self, conn_id: str, msg: WSMessage) -> None:
        """Send a message to a specific connection (non-blocking)."""
        ws = self._connections.get(conn_id)
        if ws:
            try:
                asyncio.get_event_loop().create_task(ws.send_text(msg.to_json()))
            except RuntimeError:
                pass

    async def broadcast(self, msg: WSMessage, topic: str = "") -> None:
        """Broadcast a message to all connected clients.

        Args:
            msg: Message to broadcast.
            topic: If specified, only send to clients subscribed to this topic.
        """
        targets: list[str] = []
        for conn_id, subs in self._subscriptions.items():
            if not topic or topic in subs:
                targets.append(conn_id)

        payload = msg.to_json()
        dead: list[str] = []
        for conn_id in targets:
            ws = self._connections.get(conn_id)
            if ws:
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead.append(conn_id)
            else:
                dead.append(conn_id)

        for conn_id in dead:
            self.disconnect(conn_id)

    async def broadcast_episode_progress(
        self,
        episode_id: str,
        step: str,
        progress: float,
        message: str = "",
    ) -> None:
        """Broadcast episode assembly progress."""
        msg = WSMessage(
            type=MessageType.EPISODE_PROGRESS,
            data={
                "episode_id": episode_id,
                "step": step,
                "progress": progress,
                "message": message,
            },
        )
        await self.broadcast(msg, topic="episodes")

    async def broadcast_batch_progress(
        self,
        batch_id: str,
        episode_id: str,
        completed: int,
        total: int,
        status: str,
    ) -> None:
        """Broadcast batch processing progress."""
        msg = WSMessage(
            type=MessageType.BATCH_PROGRESS,
            data={
                "batch_id": batch_id,
                "episode_id": episode_id,
                "completed": completed,
                "total": total,
                "status": status,
            },
        )
        await self.broadcast(msg, topic="batches")

    async def broadcast_qc_result(
        self,
        episode_id: str,
        status: str,
        findings_count: int,
    ) -> None:
        """Broadcast QC check results."""
        msg = WSMessage(
            type=MessageType.QC_RESULT,
            data={
                "episode_id": episode_id,
                "status": status,
                "findings_count": findings_count,
            },
        )
        await self.broadcast(msg, topic="episodes")

    @property
    def active_connections(self) -> int:
        return len(self._connections)

    def get_stats(self) -> dict[str, int]:
        all_topics: set[str] = set()
        for subs in self._subscriptions.values():
            all_topics.update(subs)
        return {
            "connections": self.active_connections,
            "topics": len(all_topics),
        }


# Global singleton
ws_manager = ConnectionManager()
