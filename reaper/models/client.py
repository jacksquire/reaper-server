"""Client and data source models."""

from datetime import datetime
from enum import Enum
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from reaper.core.database import Base


class RiskTolerance(str, Enum):
    """Client risk tolerance levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DataSourceType(str, Enum):
    """Supported data source types."""
    YOUTUBE = "youtube"
    GA4 = "ga4"
    GSC = "gsc"
    ATTIO = "attio"
    DATAFORSEO = "dataforseo"
    SE_RANKING = "se_ranking"
    WORDPRESS = "wordpress"


class SyncStatus(str, Enum):
    """Sync job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Client(Base):
    """
    Client profile for marketing automation.

    Each client has isolated data, experiments, and learnings.
    """
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # e.g., "heavy_duty_leads"
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str] = mapped_column(String(100), nullable=True)
    website_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # Strategic context
    risk_tolerance: Mapped[RiskTolerance] = mapped_column(
        SQLEnum(RiskTolerance),
        default=RiskTolerance.MEDIUM,
    )
    strategic_goals: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=list,
        comment="Top 3 strategic goals",
    )
    target_audience: Mapped[str] = mapped_column(Text, nullable=True)
    monthly_revenue: Mapped[int] = mapped_column(Integer, nullable=True)

    # Contact info
    primary_contact_email: Mapped[str] = mapped_column(String(255), nullable=True)
    primary_contact_name: Mapped[str] = mapped_column(String(255), nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    onboarded_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relationships
    data_sources: Mapped[list["DataSource"]] = relationship(
        "DataSource",
        back_populates="client",
        cascade="all, delete-orphan",
    )
    experiments: Mapped[list["Experiment"]] = relationship(
        "Experiment",
        back_populates="client",
        cascade="all, delete-orphan",
    )
    daily_decisions: Mapped[list["DailyDecision"]] = relationship(
        "DailyDecision",
        back_populates="client",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Client {self.id}: {self.name}>"


class DataSource(Base):
    """
    Data source configuration with OAuth tokens and sync settings.
    """
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_type: Mapped[DataSourceType] = mapped_column(
        SQLEnum(DataSourceType),
        nullable=False,
    )

    # External identifiers
    external_id: Mapped[str] = mapped_column(
        String(255),
        nullable=True,
        comment="YouTube channel ID, GA4 property ID, etc.",
    )
    external_name: Mapped[str] = mapped_column(String(255), nullable=True)

    # OAuth tokens (encrypted at rest via Railway)
    access_token: Mapped[str] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[str] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # API keys (for services without OAuth)
    api_key: Mapped[str] = mapped_column(Text, nullable=True)
    api_secret: Mapped[str] = mapped_column(Text, nullable=True)

    # Configuration
    config: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        comment="Source-specific configuration",
    )
    sync_schedule: Mapped[str] = mapped_column(
        String(50),
        default="daily",
        comment="Sync frequency: hourly, daily, weekly",
    )

    # Sync state
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_sync_cursor: Mapped[str] = mapped_column(
        Text,
        nullable=True,
        comment="Incremental sync cursor (page token, timestamp, etc.)",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="data_sources")
    sync_jobs: Mapped[list["SyncJob"]] = relationship(
        "SyncJob",
        back_populates="data_source",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<DataSource {self.id}: {self.client_id}/{self.source_type.value}>"


class SyncJob(Base):
    """
    ETL job tracking with error logs and metrics.
    """
    __tablename__ = "sync_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_source_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Job state
    status: Mapped[SyncStatus] = mapped_column(
        SQLEnum(SyncStatus),
        default=SyncStatus.PENDING,
    )

    # Timing
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Metrics
    records_processed: Mapped[int] = mapped_column(Integer, default=0)
    records_created: Mapped[int] = mapped_column(Integer, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, default=0)
    records_failed: Mapped[int] = mapped_column(Integer, default=0)

    # Error handling
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    error_details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    # Incremental sync
    sync_cursor_start: Mapped[str] = mapped_column(Text, nullable=True)
    sync_cursor_end: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
    )

    # Relationships
    data_source: Mapped["DataSource"] = relationship(
        "DataSource",
        back_populates="sync_jobs",
    )

    def __repr__(self) -> str:
        return f"<SyncJob {self.id}: {self.status.value}>"


# Forward references for relationships
from .experiment import Experiment, DailyDecision
