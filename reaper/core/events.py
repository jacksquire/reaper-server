"""Event bus using PostgreSQL LISTEN/NOTIFY for agent coordination.

Events flow:
- Marketing Strategist -> hypothesis_proposed -> Reaper
- Reaper -> experiment_approved -> Growth Engine
- Growth Engine -> experiment_concluded -> Reaper
- Content Engine -> content_draft_ready -> Reaper
"""

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Coroutine

import asyncpg

from .config import settings


class EventType(str, Enum):
    """Event types for agent communication."""

    # Marketing Strategist events
    HYPOTHESIS_PROPOSED = "hypothesis_proposed"
    ANOMALY_DETECTED = "anomaly_detected"

    # Reaper events
    DECISION_PENDING = "decision_pending"
    EXPERIMENT_APPROVED = "experiment_approved"
    EXPERIMENT_REJECTED = "experiment_rejected"

    # Growth Engine events
    EXPERIMENT_DEPLOYED = "experiment_deployed"
    EXPERIMENT_CONCLUDED = "experiment_concluded"
    GUARDRAIL_VIOLATED = "guardrail_violated"

    # Content Engine events
    CONTENT_DRAFT_READY = "content_draft_ready"
    CONTENT_APPROVED = "content_approved"

    # System events
    SYNC_COMPLETED = "sync_completed"
    SYNC_FAILED = "sync_failed"


@dataclass
class Event:
    """Event data structure."""

    event_type: EventType
    client_id: str
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    agent: str = ""  # Source agent

    def to_json(self) -> str:
        """Serialize event to JSON."""
        return json.dumps({
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "client_id": self.client_id,
            "agent": self.agent,
            "payload": self.payload,
            "timestamp": self.timestamp.isoformat(),
        })

    @classmethod
    def from_json(cls, data: str) -> "Event":
        """Deserialize event from JSON."""
        parsed = json.loads(data)
        return cls(
            event_id=parsed["event_id"],
            event_type=EventType(parsed["event_type"]),
            client_id=parsed["client_id"],
            agent=parsed.get("agent", ""),
            payload=parsed["payload"],
            timestamp=datetime.fromisoformat(parsed["timestamp"]),
        )


EventHandler = Callable[[Event], Coroutine[Any, Any, None]]


class EventBus:
    """
    Event bus using PostgreSQL LISTEN/NOTIFY.

    Provides publish/subscribe for agent coordination with
    persistent event storage for replay and debugging.
    """

    CHANNEL = "reaper_events"

    def __init__(self):
        self._pool: asyncpg.Pool | None = None
        self._handlers: dict[EventType, list[EventHandler]] = {}
        self._listen_task: asyncio.Task | None = None

    async def connect(self) -> None:
        """Initialize connection pool."""
        if self._pool is None:
            self._pool = await asyncpg.create_pool(
                settings.database_url,
                min_size=2,
                max_size=10,
            )

    async def disconnect(self) -> None:
        """Close connection pool."""
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def publish(self, event: Event) -> None:
        """
        Publish an event to the bus.

        Events are persisted to the events table and broadcast
        via NOTIFY to all listeners.
        """
        await self.connect()

        async with self._pool.acquire() as conn:
            # Persist event to database
            await conn.execute(
                """
                INSERT INTO events (
                    event_id, event_type, client_id, agent, payload, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6)
                """,
                event.event_id,
                event.event_type.value,
                event.client_id,
                event.agent,
                json.dumps(event.payload),
                event.timestamp,
            )

            # Broadcast via NOTIFY
            await conn.execute(
                f"NOTIFY {self.CHANNEL}, $1",
                event.to_json(),
            )

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """
        Subscribe a handler to an event type.

        Args:
            event_type: Type of event to handle
            handler: Async function to call when event received
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def _handle_notification(self, conn, pid, channel, payload) -> None:
        """Process incoming notification."""
        try:
            event = Event.from_json(payload)
            handlers = self._handlers.get(event.event_type, [])
            for handler in handlers:
                try:
                    await handler(event)
                except Exception as e:
                    print(f"Handler error for {event.event_type}: {e}")
        except Exception as e:
            print(f"Failed to parse event: {e}")

    async def start_listening(self) -> None:
        """Start listening for events in background."""
        await self.connect()

        async def listen_loop():
            async with self._pool.acquire() as conn:
                await conn.add_listener(self.CHANNEL, self._handle_notification)
                while True:
                    await asyncio.sleep(1)

        self._listen_task = asyncio.create_task(listen_loop())

    async def stop_listening(self) -> None:
        """Stop listening for events."""
        if self._listen_task:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
            self._listen_task = None

    async def get_pending_events(
        self,
        client_id: str,
        event_types: list[EventType] | None = None,
        since: datetime | None = None,
    ) -> list[Event]:
        """
        Retrieve pending events from database.

        Args:
            client_id: Filter by client
            event_types: Filter by event types
            since: Only events after this timestamp

        Returns:
            List of events
        """
        await self.connect()

        query = """
            SELECT event_id, event_type, client_id, agent, payload, created_at
            FROM events
            WHERE client_id = $1
        """
        params = [client_id]

        if event_types:
            query += f" AND event_type = ANY($2)"
            params.append([et.value for et in event_types])

        if since:
            query += f" AND created_at > ${len(params) + 1}"
            params.append(since)

        query += " ORDER BY created_at ASC"

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        return [
            Event(
                event_id=row["event_id"],
                event_type=EventType(row["event_type"]),
                client_id=row["client_id"],
                agent=row["agent"],
                payload=json.loads(row["payload"]),
                timestamp=row["created_at"],
            )
            for row in rows
        ]


# Global instance
_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Get global event bus instance."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus
