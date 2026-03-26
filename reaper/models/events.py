"""Event model for persistent event storage."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reaper.core.database import Base


class Event(Base):
    """
    Persistent event storage for agent communication.

    Events are published via PostgreSQL NOTIFY and stored here
    for replay, debugging, and auditing.
    """
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Event identification
    event_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Context
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    agent: Mapped[str] = mapped_column(
        String(50),
        nullable=True,
        comment="Source agent that published this event",
    )

    # Payload
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    # Processing state
    processed: Mapped[bool] = mapped_column(default=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    processed_by: Mapped[str] = mapped_column(String(50), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    __table_args__ = (
        Index("ix_events_client_type", "client_id", "event_type"),
        Index("ix_events_client_created", "client_id", "created_at"),
        Index("ix_events_unprocessed", "client_id", "processed", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Event {self.event_id}: {self.event_type}>"
