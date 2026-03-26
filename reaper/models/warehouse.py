"""Data warehouse models for raw data and fact tables."""

from datetime import datetime, date
from typing import Any

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from reaper.core.database import Base


# =============================================================================
# Raw Data Tables (ETL landing zone)
# =============================================================================


class RawYouTubeVideo(Base):
    """Raw YouTube video data including transcripts."""
    __tablename__ = "raw_youtube_videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Video identifiers
    video_id: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    channel_id: Mapped[str] = mapped_column(String(50), nullable=False)

    # Metadata
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=True)
    thumbnail_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # Transcript
    transcript: Mapped[str] = mapped_column(Text, nullable=True)
    transcript_language: Mapped[str] = mapped_column(String(10), nullable=True)
    has_manual_captions: Mapped[bool] = mapped_column(default=False)

    # Metrics (snapshot at sync time)
    view_count: Mapped[int] = mapped_column(BigInteger, default=0)
    like_count: Mapped[int] = mapped_column(Integer, default=0)
    comment_count: Mapped[int] = mapped_column(Integer, default=0)

    # Tags and categories
    tags: Mapped[list[str]] = mapped_column(JSONB, default=list)
    category_id: Mapped[str] = mapped_column(String(50), nullable=True)

    # Sync metadata
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_raw_youtube_videos_client_published", "client_id", "published_at"),
    )


class RawGA4Event(Base):
    """Raw Google Analytics 4 event data."""
    __tablename__ = "raw_ga4_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Date (partitioning key)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Dimensions
    source: Mapped[str] = mapped_column(String(255), nullable=True)
    medium: Mapped[str] = mapped_column(String(255), nullable=True)
    campaign: Mapped[str] = mapped_column(String(255), nullable=True)
    landing_page: Mapped[str] = mapped_column(String(1000), nullable=True)
    page_path: Mapped[str] = mapped_column(String(1000), nullable=True)
    device_category: Mapped[str] = mapped_column(String(50), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=True)

    # Metrics
    sessions: Mapped[int] = mapped_column(Integer, default=0)
    engaged_sessions: Mapped[int] = mapped_column(Integer, default=0)
    users: Mapped[int] = mapped_column(Integer, default=0)
    new_users: Mapped[int] = mapped_column(Integer, default=0)
    page_views: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    revenue: Mapped[float] = mapped_column(Float, default=0.0)
    bounce_rate: Mapped[float] = mapped_column(Float, nullable=True)
    avg_session_duration: Mapped[float] = mapped_column(Float, nullable=True)

    # Sync metadata
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_raw_ga4_events_client_date", "client_id", "event_date"),
    )


class RawSerpData(Base):
    """Raw SERP data from DataForSEO or SE Ranking."""
    __tablename__ = "raw_serp_data"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Keyword
    keyword: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(100), default="United States")
    language: Mapped[str] = mapped_column(String(10), default="en")

    # Ranking
    check_date: Mapped[date] = mapped_column(Date, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=True)
    previous_position: Mapped[int] = mapped_column(Integer, nullable=True)
    position_change: Mapped[int] = mapped_column(Integer, nullable=True)

    # Search volume and competition
    search_volume: Mapped[int] = mapped_column(Integer, nullable=True)
    cpc: Mapped[float] = mapped_column(Float, nullable=True)
    competition: Mapped[float] = mapped_column(Float, nullable=True)

    # SERP features
    serp_features: Mapped[list[str]] = mapped_column(JSONB, default=list)
    featured_snippet: Mapped[bool] = mapped_column(default=False)

    # Sync metadata
    source: Mapped[str] = mapped_column(String(50), default="dataforseo")
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_raw_serp_data_client_keyword_date", "client_id", "keyword", "check_date"),
    )


class RawGSCQuery(Base):
    """Raw Google Search Console query data."""
    __tablename__ = "raw_gsc_queries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Query details
    query_date: Mapped[date] = mapped_column(Date, nullable=False)
    query: Mapped[str] = mapped_column(String(500), nullable=False)
    page: Mapped[str] = mapped_column(String(1000), nullable=True)
    country: Mapped[str] = mapped_column(String(10), nullable=True)
    device: Mapped[str] = mapped_column(String(20), nullable=True)

    # Metrics
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    ctr: Mapped[float] = mapped_column(Float, nullable=True)
    position: Mapped[float] = mapped_column(Float, nullable=True)

    # Sync metadata
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_raw_gsc_queries_client_date", "client_id", "query_date"),
    )


class RawCRMContact(Base):
    """Raw CRM contact data from Attio."""
    __tablename__ = "raw_crm_contacts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # External IDs
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    external_source: Mapped[str] = mapped_column(String(50), default="attio")

    # Contact info
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=True)
    company: Mapped[str] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=True)

    # Lead info
    lead_source: Mapped[str] = mapped_column(String(100), nullable=True)
    lead_status: Mapped[str] = mapped_column(String(50), nullable=True)

    # Attribution
    first_touch_source: Mapped[str] = mapped_column(String(255), nullable=True)
    first_touch_medium: Mapped[str] = mapped_column(String(255), nullable=True)
    first_touch_campaign: Mapped[str] = mapped_column(String(255), nullable=True)
    first_touch_landing_page: Mapped[str] = mapped_column(String(1000), nullable=True)

    # Dates
    contact_created_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Additional data
    custom_fields: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    tags: Mapped[list[str]] = mapped_column(JSONB, default=list)

    # Sync metadata
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_raw_crm_contacts_client_external", "client_id", "external_id"),
    )


class RawCRMDeal(Base):
    """Raw CRM deal/opportunity data from Attio."""
    __tablename__ = "raw_crm_deals"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # External IDs
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_external_id: Mapped[str] = mapped_column(String(255), nullable=True)

    # Deal info
    name: Mapped[str] = mapped_column(String(500), nullable=True)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    probability: Mapped[float] = mapped_column(Float, nullable=True)

    # Dates
    deal_created_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    expected_close_date: Mapped[date] = mapped_column(Date, nullable=True)
    actual_close_date: Mapped[date] = mapped_column(Date, nullable=True)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Outcome
    is_won: Mapped[bool] = mapped_column(nullable=True)
    is_lost: Mapped[bool] = mapped_column(nullable=True)
    loss_reason: Mapped[str] = mapped_column(String(255), nullable=True)

    # Additional data
    custom_fields: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    # Sync metadata
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_raw_crm_deals_client_stage", "client_id", "stage"),
    )


# =============================================================================
# Fact Tables (Transformed/Aggregated)
# =============================================================================


class FactTrafficDaily(Base):
    """Daily traffic rollup by client, source, and landing page."""
    __tablename__ = "fact_traffic_daily"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    fact_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Dimensions
    source: Mapped[str] = mapped_column(String(255), nullable=True)
    medium: Mapped[str] = mapped_column(String(255), nullable=True)
    landing_page: Mapped[str] = mapped_column(String(1000), nullable=True)

    # Traffic metrics
    sessions: Mapped[int] = mapped_column(Integer, default=0)
    users: Mapped[int] = mapped_column(Integer, default=0)
    new_users: Mapped[int] = mapped_column(Integer, default=0)
    page_views: Mapped[int] = mapped_column(Integer, default=0)

    # Engagement
    bounce_rate: Mapped[float] = mapped_column(Float, nullable=True)
    avg_session_duration: Mapped[float] = mapped_column(Float, nullable=True)

    # Conversions
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    conversion_rate: Mapped[float] = mapped_column(Float, nullable=True)
    revenue: Mapped[float] = mapped_column(Float, default=0.0)

    # Week-over-week deltas (calculated during transform)
    sessions_wow_change: Mapped[float] = mapped_column(Float, nullable=True)
    conversions_wow_change: Mapped[float] = mapped_column(Float, nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_fact_traffic_daily_client_date", "client_id", "fact_date"),
    )


class FactKeywordPerformance(Base):
    """Keyword performance tracking over time."""
    __tablename__ = "fact_keyword_performance"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    fact_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Keyword
    keyword: Mapped[str] = mapped_column(String(500), nullable=False)
    target_url: Mapped[str] = mapped_column(String(1000), nullable=True)

    # Position
    position: Mapped[float] = mapped_column(Float, nullable=True)
    position_change_7d: Mapped[float] = mapped_column(Float, nullable=True)
    position_change_30d: Mapped[float] = mapped_column(Float, nullable=True)

    # Organic traffic (from GSC)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    ctr: Mapped[float] = mapped_column(Float, nullable=True)

    # Value estimates
    search_volume: Mapped[int] = mapped_column(Integer, nullable=True)
    estimated_traffic: Mapped[int] = mapped_column(Integer, nullable=True)
    estimated_value: Mapped[float] = mapped_column(Float, nullable=True)

    # Classification
    intent: Mapped[str] = mapped_column(String(50), nullable=True)
    difficulty: Mapped[float] = mapped_column(Float, nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_fact_keyword_client_date", "client_id", "fact_date"),
    )


class FactPipelineDaily(Base):
    """Daily pipeline snapshot by stage."""
    __tablename__ = "fact_pipeline_daily"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    fact_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Stage
    stage: Mapped[str] = mapped_column(String(100), nullable=False)

    # Counts
    deal_count: Mapped[int] = mapped_column(Integer, default=0)
    deal_count_change_7d: Mapped[int] = mapped_column(Integer, nullable=True)

    # Value
    total_value: Mapped[float] = mapped_column(Float, default=0.0)
    weighted_value: Mapped[float] = mapped_column(Float, default=0.0)

    # Conversion metrics
    stage_conversion_rate: Mapped[float] = mapped_column(Float, nullable=True)
    avg_days_in_stage: Mapped[float] = mapped_column(Float, nullable=True)

    # New deals entering this stage
    deals_entered: Mapped[int] = mapped_column(Integer, default=0)
    deals_exited: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_fact_pipeline_client_date", "client_id", "fact_date"),
    )
