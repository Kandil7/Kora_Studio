"""Tests for WebSocket connection manager."""

from __future__ import annotations

import asyncio
import json

import pytest

from kora.apps.api.websocket import ConnectionManager, MessageType, WSMessage


# ── WSMessage Tests ───────────────────────────────────────────────────────────


class TestWSMessage:
    def test_default_timestamp(self):
        msg = WSMessage(type=MessageType.PING)
        assert msg.timestamp > 0

    def test_to_json(self):
        msg = WSMessage(type=MessageType.PONG, data={"key": "value"})
        raw = msg.to_json()
        parsed = json.loads(raw)
        assert parsed["type"] == "pong"
        assert parsed["data"]["key"] == "value"

    def test_custom_timestamp(self):
        msg = WSMessage(type=MessageType.ERROR, timestamp=12345.0)
        assert msg.timestamp == 12345.0

    def test_subscribe_type(self):
        msg = WSMessage(type=MessageType.SUBSCRIBE, data={"topic": "episodes"})
        parsed = json.loads(msg.to_json())
        assert parsed["type"] == "subscribe"

    def test_batch_progress_type(self):
        msg = WSMessage(
            type=MessageType.BATCH_PROGRESS,
            data={"batch_id": "b1", "completed": 3, "total": 10},
        )
        parsed = json.loads(msg.to_json())
        assert parsed["data"]["batch_id"] == "b1"


# ── ConnectionManager Sync Tests ──────────────────────────────────────────────


class TestConnectionManager:
    def test_init(self):
        mgr = ConnectionManager()
        assert mgr.active_connections == 0

    def test_stats_empty(self):
        mgr = ConnectionManager()
        stats = mgr.get_stats()
        assert stats["connections"] == 0

    def test_disconnect_nonexistent(self):
        mgr = ConnectionManager()
        mgr.disconnect("nonexistent")  # should not raise

    def test_handle_message_invalid_json(self):
        mgr = ConnectionManager()
        mgr.handle_message("conn1", "not json")  # should not raise

    def test_subscribe_topic(self):
        mgr = ConnectionManager()
        mgr._connections["c1"] = None  # type: ignore
        mgr._subscriptions["c1"] = set()
        msg = WSMessage(type=MessageType.SUBSCRIBE, data={"topic": "episodes"})
        mgr.handle_message("c1", msg.to_json())
        assert "episodes" in mgr._subscriptions["c1"]

    def test_unsubscribe_topic(self):
        mgr = ConnectionManager()
        mgr._connections["c1"] = None
        mgr._subscriptions["c1"] = {"episodes"}
        msg = WSMessage(type=MessageType.UNSUBSCRIBE, data={"topic": "episodes"})
        mgr.handle_message("c1", msg.to_json())
        assert "episodes" not in mgr._subscriptions["c1"]

    def test_ping_handles_exception_gracefully(self):
        """Ping with no connection should not raise."""
        mgr = ConnectionManager()
        mgr._connections["c1"] = None  # type: ignore
        mgr._subscriptions["c1"] = set()
        msg = WSMessage(type=MessageType.PING)
        mgr.handle_message("c1", msg.to_json())  # should not raise


# ── Mock WebSocket ────────────────────────────────────────────────────────────


class MockWebSocket:
    """Mock WebSocket for testing broadcasts."""

    def __init__(self) -> None:
        self.messages: list[str] = []
        self.closed = False

    async def accept(self) -> None:
        pass

    async def send_text(self, text: str) -> None:
        if self.closed:
            raise Exception("Connection closed")
        self.messages.append(text)

    async def receive_text(self) -> str:
        return ""


# ── Async Tests ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_connect_and_disconnect():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    conn_id = await mgr.connect(ws)
    assert conn_id.startswith("conn_")
    assert mgr.active_connections == 1
    mgr.disconnect(conn_id)
    assert mgr.active_connections == 0


@pytest.mark.asyncio
async def test_broadcast_reaches_all():
    mgr = ConnectionManager()
    ws1 = MockWebSocket()
    ws2 = MockWebSocket()
    c1 = await mgr.connect(ws1)
    c2 = await mgr.connect(ws2)

    msg = WSMessage(type=MessageType.PONG, data={"test": 1})
    await mgr.broadcast(msg)

    assert len(ws1.messages) == 1
    assert len(ws2.messages) == 1
    mgr.disconnect(c1)
    mgr.disconnect(c2)


@pytest.mark.asyncio
async def test_broadcast_with_topic_filter():
    mgr = ConnectionManager()
    ws1 = MockWebSocket()
    ws2 = MockWebSocket()
    c1 = await mgr.connect(ws1)
    c2 = await mgr.connect(ws2)

    mgr._subscriptions[c1].add("episodes")

    msg = WSMessage(type=MessageType.EPISODE_PROGRESS)
    await mgr.broadcast(msg, topic="episodes")

    assert len(ws1.messages) == 1
    assert len(ws2.messages) == 0
    mgr.disconnect(c1)
    mgr.disconnect(c2)


@pytest.mark.asyncio
async def test_broadcast_removes_dead_connections():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    ws.closed = True
    c1 = await mgr.connect(ws)

    msg = WSMessage(type=MessageType.PONG)
    await mgr.broadcast(msg)

    assert mgr.active_connections == 0


@pytest.mark.asyncio
async def test_broadcast_episode_progress():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    c1 = await mgr.connect(ws)
    mgr._subscriptions[c1].add("episodes")

    await mgr.broadcast_episode_progress("ep001", "tts", 0.5, "Generating...")

    assert len(ws.messages) == 1
    data = json.loads(ws.messages[0])
    assert data["type"] == "episode_progress"
    assert data["data"]["episode_id"] == "ep001"
    assert data["data"]["progress"] == 0.5
    mgr.disconnect(c1)


@pytest.mark.asyncio
async def test_broadcast_batch_progress():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    c1 = await mgr.connect(ws)
    mgr._subscriptions[c1].add("batches")

    await mgr.broadcast_batch_progress("b1", "ep001", 3, 10, "running")

    assert len(ws.messages) == 1
    data = json.loads(ws.messages[0])
    assert data["type"] == "batch_progress"
    assert data["data"]["completed"] == 3
    mgr.disconnect(c1)


@pytest.mark.asyncio
async def test_broadcast_qc_result():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    c1 = await mgr.connect(ws)
    mgr._subscriptions[c1].add("episodes")

    await mgr.broadcast_qc_result("ep001", "PASS", 0)

    assert len(ws.messages) == 1
    data = json.loads(ws.messages[0])
    assert data["type"] == "qc_result"
    assert data["data"]["status"] == "PASS"
    mgr.disconnect(c1)


@pytest.mark.asyncio
async def test_stats_with_connections():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    c1 = await mgr.connect(ws)
    stats = mgr.get_stats()
    assert stats["connections"] == 1
    mgr.disconnect(c1)


@pytest.mark.asyncio
async def test_broadcast_no_topic_sends_to_all():
    mgr = ConnectionManager()
    ws1 = MockWebSocket()
    ws2 = MockWebSocket()
    c1 = await mgr.connect(ws1)
    c2 = await mgr.connect(ws2)

    mgr._subscriptions[c1].add("episodes")
    # c2 has no subscriptions

    msg = WSMessage(type=MessageType.PONG)
    await mgr.broadcast(msg)  # no topic filter

    assert len(ws1.messages) == 1
    assert len(ws2.messages) == 1
    mgr.disconnect(c1)
    mgr.disconnect(c2)


@pytest.mark.asyncio
async def test_system_status_broadcast():
    mgr = ConnectionManager()
    ws = MockWebSocket()
    c1 = await mgr.connect(ws)

    msg = WSMessage(
        type=MessageType.SYSTEM_STATUS,
        data={"gpu": "RTX 5000", "vram_gb": 16.0},
    )
    await mgr.broadcast(msg)

    assert len(ws.messages) == 1
    data = json.loads(ws.messages[0])
    assert data["data"]["gpu"] == "RTX 5000"
    mgr.disconnect(c1)
