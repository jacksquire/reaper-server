"""Initial schema - all core and warehouse tables.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-03-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ==========================================================================
    # Core Tables
    # ==========================================================================

    # Clients
    op.create_table(
        "clients",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("industry", sa.String(100), nullable=True),
        sa.Column("website_url", sa.String(500), nullable=True),
        sa.Column(
            "risk_tolerance",
            sa.Enum("low", "medium", "high", name="risk_tolerance_enum"),
            default="medium",
        ),
        sa.Column("strategic_goals", postgresql.JSONB, default=[]),
        sa.Column("target_audience", sa.Text, nullable=True),
        sa.Column("monthly_revenue", sa.Integer, nullable=True),
        sa.Column("primary_contact_email", sa.String(255), nullable=True),
        sa.Column("primary_contact_name", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("onboarded_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Data Sources
    op.create_table(
        "data_sources",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_type",
            sa.Enum(
                "youtube", "ga4", "gsc", "attio", "dataforseo", "se_ranking", "wordpress",
                name="data_source_type_enum"
            ),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("external_name", sa.String(255), nullable=True),
        sa.Column("access_token", sa.Text, nullable=True),
        sa.Column("refresh_token", sa.Text, nullable=True),
        sa.Column("token_expires_at", sa.DateTime, nullable=True),
        sa.Column("api_key", sa.Text, nullable=True),
        sa.Column("api_secret", sa.Text, nullable=True),
        sa.Column("config", postgresql.JSONB, default={}),
        sa.Column("sync_schedule", sa.String(50), default="daily"),
        sa.Column("is_enabled", sa.Boolean, default=True),
        sa.Column("last_synced_at", sa.DateTime, nullable=True),
        sa.Column("last_sync_cursor", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_data_sources_client_id", "data_sources", ["client_id"])

    # Sync Jobs
    op.create_table(
        "sync_jobs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "data_source_id",
            sa.Integer,
            sa.ForeignKey("data_sources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum("pending", "running", "completed", "failed", name="sync_status_enum"),
            default="pending",
        ),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("completed_at", sa.DateTime, nullable=True),
        sa.Column("records_processed", sa.Integer, default=0),
        sa.Column("records_created", sa.Integer, default=0),
        sa.Column("records_updated", sa.Integer, default=0),
        sa.Column("records_failed", sa.Integer, default=0),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("error_details", postgresql.JSONB, nullable=True),
        sa.Column("retry_count", sa.Integer, default=0),
        sa.Column("sync_cursor_start", sa.Text, nullable=True),
        sa.Column("sync_cursor_end", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_sync_jobs_data_source_id", "sync_jobs", ["data_source_id"])
    op.create_index("ix_sync_jobs_client_id", "sync_jobs", ["client_id"])

    # Experiments
    op.create_table(
        "experiments",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hypothesis", sa.Text, nullable=False),
        sa.Column("hypothesis_source", sa.String(50), default="marketing_strategist"),
        sa.Column("target_page", sa.String(500), nullable=True),
        sa.Column("target_element", sa.String(255), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "proposed", "pending_approval", "approved", "rejected", "deploying",
                "running", "paused", "analyzing", "concluded", "cancelled",
                name="experiment_status_enum"
            ),
            default="proposed",
        ),
        sa.Column(
            "result",
            sa.Enum(
                "pending", "significant_win", "significant_loss", "inconclusive",
                "guardrail_violated",
                name="experiment_result_enum"
            ),
            default="pending",
        ),
        sa.Column("variants", postgresql.JSONB, default={}),
        sa.Column("traffic_split", postgresql.JSONB, default={"control": 0.5, "treatment": 0.5}),
        sa.Column("baseline_rate", sa.Float, nullable=True),
        sa.Column("minimum_detectable_effect", sa.Float, default=0.05),
        sa.Column("required_sample_size", sa.Integer, nullable=True),
        sa.Column("current_sample_size", sa.Integer, default=0),
        sa.Column("estimated_duration_days", sa.Integer, nullable=True),
        sa.Column("guardrail_metrics", postgresql.JSONB, default={}),
        sa.Column("guardrail_violated", sa.Boolean, default=False),
        sa.Column("lift_percentage", sa.Float, nullable=True),
        sa.Column("p_value", sa.Float, nullable=True),
        sa.Column("confidence_interval", postgresql.JSONB, nullable=True),
        sa.Column("statistical_power", sa.Float, nullable=True),
        sa.Column("hypothesis_clarity_score", sa.Integer, nullable=True),
        sa.Column("data_quality_score", sa.Integer, nullable=True),
        sa.Column("resource_feasibility_score", sa.Integer, nullable=True),
        sa.Column("risk_assessment_score", sa.Integer, nullable=True),
        sa.Column("strategic_fit_score", sa.Integer, nullable=True),
        sa.Column("total_score", sa.Integer, nullable=True),
        sa.Column("priority", sa.Integer, default=50),
        sa.Column("proposed_at", sa.DateTime, default=sa.func.now()),
        sa.Column("approved_at", sa.DateTime, nullable=True),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("concluded_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_experiments_client_id", "experiments", ["client_id"])
    op.create_index("ix_experiments_status", "experiments", ["status"])

    # Actions
    op.create_table(
        "actions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "experiment_id",
            sa.Integer,
            sa.ForeignKey("experiments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "action_type",
            sa.Enum(
                "cta_update", "page_variant", "email_send", "ad_creative", "content_publish",
                name="action_type_enum"
            ),
            nullable=False,
        ),
        sa.Column("variant", sa.String(50), default="treatment"),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("target_url", sa.String(500), nullable=True),
        sa.Column("target_element_id", sa.String(255), nullable=True),
        sa.Column("previous_state", postgresql.JSONB, nullable=True),
        sa.Column("new_state", postgresql.JSONB, nullable=True),
        sa.Column("is_deployed", sa.Boolean, default=False),
        sa.Column("deployed_at", sa.DateTime, nullable=True),
        sa.Column("rolled_back_at", sa.DateTime, nullable=True),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_actions_experiment_id", "actions", ["experiment_id"])

    # Observations
    op.create_table(
        "observations",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "experiment_id",
            sa.Integer,
            sa.ForeignKey("experiments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("observation_date", sa.Date, nullable=False),
        sa.Column("variant", sa.String(50), nullable=False),
        sa.Column("sessions", sa.Integer, default=0),
        sa.Column("unique_visitors", sa.Integer, default=0),
        sa.Column("conversions", sa.Integer, default=0),
        sa.Column("conversion_rate", sa.Float, nullable=True),
        sa.Column("revenue", sa.Float, nullable=True),
        sa.Column("bounce_rate", sa.Float, nullable=True),
        sa.Column("avg_time_on_page", sa.Float, nullable=True),
        sa.Column("exit_rate", sa.Float, nullable=True),
        sa.Column("metrics", postgresql.JSONB, default={}),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_observations_experiment_date", "observations", ["experiment_id", "observation_date"])

    # Daily Decisions
    op.create_table(
        "daily_decisions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("decision_date", sa.Date, nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("full_content", sa.Text, nullable=False),
        sa.Column(
            "experiment_id",
            sa.Integer,
            sa.ForeignKey("experiments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("decision_type", sa.String(50), default="experiment_approval"),
        sa.Column("priority_score", sa.Integer, default=50),
        sa.Column("quality_score", sa.Integer, nullable=True),
        sa.Column("risk_level", sa.String(20), default="medium"),
        sa.Column("historical_precedent", sa.Text, nullable=True),
        sa.Column("memory_references", postgresql.JSONB, default=[]),
        sa.Column(
            "status",
            sa.Enum(
                "pending", "approved", "rejected", "auto_approved", "expired",
                name="decision_status_enum"
            ),
            default="pending",
        ),
        sa.Column("client_response", sa.Text, nullable=True),
        sa.Column("email_sent_at", sa.DateTime, nullable=True),
        sa.Column("email_opened_at", sa.DateTime, nullable=True),
        sa.Column("responded_at", sa.DateTime, nullable=True),
        sa.Column("auto_approve_after", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_daily_decisions_client_date", "daily_decisions", ["client_id", "decision_date"])

    # Events
    op.create_table(
        "events",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(50), nullable=False, unique=True),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("agent", sa.String(50), nullable=True),
        sa.Column("payload", postgresql.JSONB, nullable=False),
        sa.Column("processed", sa.Boolean, default=False),
        sa.Column("processed_at", sa.DateTime, nullable=True),
        sa.Column("processed_by", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_events_event_id", "events", ["event_id"])
    op.create_index("ix_events_client_type", "events", ["client_id", "event_type"])
    op.create_index("ix_events_client_created", "events", ["client_id", "created_at"])
    op.create_index("ix_events_unprocessed", "events", ["client_id", "processed", "created_at"])

    # ==========================================================================
    # Warehouse Tables
    # ==========================================================================

    # Raw YouTube Videos
    op.create_table(
        "raw_youtube_videos",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("video_id", sa.String(50), nullable=False, unique=True),
        sa.Column("channel_id", sa.String(50), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("published_at", sa.DateTime, nullable=False),
        sa.Column("duration_seconds", sa.Integer, nullable=True),
        sa.Column("thumbnail_url", sa.String(500), nullable=True),
        sa.Column("transcript", sa.Text, nullable=True),
        sa.Column("transcript_language", sa.String(10), nullable=True),
        sa.Column("has_manual_captions", sa.Boolean, default=False),
        sa.Column("view_count", sa.BigInteger, default=0),
        sa.Column("like_count", sa.Integer, default=0),
        sa.Column("comment_count", sa.Integer, default=0),
        sa.Column("tags", postgresql.JSONB, default=[]),
        sa.Column("category_id", sa.String(50), nullable=True),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
        sa.Column("raw_data", postgresql.JSONB, nullable=True),
    )
    op.create_index("ix_raw_youtube_videos_client_id", "raw_youtube_videos", ["client_id"])
    op.create_index(
        "ix_raw_youtube_videos_client_published",
        "raw_youtube_videos",
        ["client_id", "published_at"],
    )

    # Raw GA4 Events
    op.create_table(
        "raw_ga4_events",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_date", sa.Date, nullable=False),
        sa.Column("source", sa.String(255), nullable=True),
        sa.Column("medium", sa.String(255), nullable=True),
        sa.Column("campaign", sa.String(255), nullable=True),
        sa.Column("landing_page", sa.String(1000), nullable=True),
        sa.Column("page_path", sa.String(1000), nullable=True),
        sa.Column("device_category", sa.String(50), nullable=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("sessions", sa.Integer, default=0),
        sa.Column("engaged_sessions", sa.Integer, default=0),
        sa.Column("users", sa.Integer, default=0),
        sa.Column("new_users", sa.Integer, default=0),
        sa.Column("page_views", sa.Integer, default=0),
        sa.Column("conversions", sa.Integer, default=0),
        sa.Column("revenue", sa.Float, default=0.0),
        sa.Column("bounce_rate", sa.Float, nullable=True),
        sa.Column("avg_session_duration", sa.Float, nullable=True),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_raw_ga4_events_client_id", "raw_ga4_events", ["client_id"])
    op.create_index("ix_raw_ga4_events_client_date", "raw_ga4_events", ["client_id", "event_date"])

    # Raw SERP Data
    op.create_table(
        "raw_serp_data",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("keyword", sa.String(500), nullable=False),
        sa.Column("location", sa.String(100), default="United States"),
        sa.Column("language", sa.String(10), default="en"),
        sa.Column("check_date", sa.Date, nullable=False),
        sa.Column("position", sa.Integer, nullable=True),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("previous_position", sa.Integer, nullable=True),
        sa.Column("position_change", sa.Integer, nullable=True),
        sa.Column("search_volume", sa.Integer, nullable=True),
        sa.Column("cpc", sa.Float, nullable=True),
        sa.Column("competition", sa.Float, nullable=True),
        sa.Column("serp_features", postgresql.JSONB, default=[]),
        sa.Column("featured_snippet", sa.Boolean, default=False),
        sa.Column("source", sa.String(50), default="dataforseo"),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
        sa.Column("raw_data", postgresql.JSONB, nullable=True),
    )
    op.create_index("ix_raw_serp_data_client_id", "raw_serp_data", ["client_id"])
    op.create_index(
        "ix_raw_serp_data_client_keyword_date",
        "raw_serp_data",
        ["client_id", "keyword", "check_date"],
    )

    # Raw GSC Queries
    op.create_table(
        "raw_gsc_queries",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("query_date", sa.Date, nullable=False),
        sa.Column("query", sa.String(500), nullable=False),
        sa.Column("page", sa.String(1000), nullable=True),
        sa.Column("country", sa.String(10), nullable=True),
        sa.Column("device", sa.String(20), nullable=True),
        sa.Column("clicks", sa.Integer, default=0),
        sa.Column("impressions", sa.Integer, default=0),
        sa.Column("ctr", sa.Float, nullable=True),
        sa.Column("position", sa.Float, nullable=True),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_raw_gsc_queries_client_id", "raw_gsc_queries", ["client_id"])
    op.create_index("ix_raw_gsc_queries_client_date", "raw_gsc_queries", ["client_id", "query_date"])

    # Raw CRM Contacts
    op.create_table(
        "raw_crm_contacts",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("external_source", sa.String(50), default="attio"),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("company", sa.String(255), nullable=True),
        sa.Column("title", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("lead_source", sa.String(100), nullable=True),
        sa.Column("lead_status", sa.String(50), nullable=True),
        sa.Column("first_touch_source", sa.String(255), nullable=True),
        sa.Column("first_touch_medium", sa.String(255), nullable=True),
        sa.Column("first_touch_campaign", sa.String(255), nullable=True),
        sa.Column("first_touch_landing_page", sa.String(1000), nullable=True),
        sa.Column("contact_created_at", sa.DateTime, nullable=True),
        sa.Column("last_activity_at", sa.DateTime, nullable=True),
        sa.Column("custom_fields", postgresql.JSONB, default={}),
        sa.Column("tags", postgresql.JSONB, default=[]),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
        sa.Column("raw_data", postgresql.JSONB, nullable=True),
    )
    op.create_index("ix_raw_crm_contacts_client_id", "raw_crm_contacts", ["client_id"])
    op.create_index(
        "ix_raw_crm_contacts_client_external",
        "raw_crm_contacts",
        ["client_id", "external_id"],
    )

    # Raw CRM Deals
    op.create_table(
        "raw_crm_deals",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("contact_external_id", sa.String(255), nullable=True),
        sa.Column("name", sa.String(500), nullable=True),
        sa.Column("stage", sa.String(100), nullable=False),
        sa.Column("value", sa.Float, nullable=True),
        sa.Column("currency", sa.String(10), default="USD"),
        sa.Column("probability", sa.Float, nullable=True),
        sa.Column("deal_created_at", sa.DateTime, nullable=True),
        sa.Column("expected_close_date", sa.Date, nullable=True),
        sa.Column("actual_close_date", sa.Date, nullable=True),
        sa.Column("last_activity_at", sa.DateTime, nullable=True),
        sa.Column("is_won", sa.Boolean, nullable=True),
        sa.Column("is_lost", sa.Boolean, nullable=True),
        sa.Column("loss_reason", sa.String(255), nullable=True),
        sa.Column("custom_fields", postgresql.JSONB, default={}),
        sa.Column("synced_at", sa.DateTime, default=sa.func.now()),
        sa.Column("raw_data", postgresql.JSONB, nullable=True),
    )
    op.create_index("ix_raw_crm_deals_client_id", "raw_crm_deals", ["client_id"])
    op.create_index("ix_raw_crm_deals_client_stage", "raw_crm_deals", ["client_id", "stage"])

    # ==========================================================================
    # Fact Tables
    # ==========================================================================

    # Fact Traffic Daily
    op.create_table(
        "fact_traffic_daily",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fact_date", sa.Date, nullable=False),
        sa.Column("source", sa.String(255), nullable=True),
        sa.Column("medium", sa.String(255), nullable=True),
        sa.Column("landing_page", sa.String(1000), nullable=True),
        sa.Column("sessions", sa.Integer, default=0),
        sa.Column("users", sa.Integer, default=0),
        sa.Column("new_users", sa.Integer, default=0),
        sa.Column("page_views", sa.Integer, default=0),
        sa.Column("bounce_rate", sa.Float, nullable=True),
        sa.Column("avg_session_duration", sa.Float, nullable=True),
        sa.Column("conversions", sa.Integer, default=0),
        sa.Column("conversion_rate", sa.Float, nullable=True),
        sa.Column("revenue", sa.Float, default=0.0),
        sa.Column("sessions_wow_change", sa.Float, nullable=True),
        sa.Column("conversions_wow_change", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_fact_traffic_daily_client_id", "fact_traffic_daily", ["client_id"])
    op.create_index(
        "ix_fact_traffic_daily_client_date",
        "fact_traffic_daily",
        ["client_id", "fact_date"],
    )

    # Fact Keyword Performance
    op.create_table(
        "fact_keyword_performance",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fact_date", sa.Date, nullable=False),
        sa.Column("keyword", sa.String(500), nullable=False),
        sa.Column("target_url", sa.String(1000), nullable=True),
        sa.Column("position", sa.Float, nullable=True),
        sa.Column("position_change_7d", sa.Float, nullable=True),
        sa.Column("position_change_30d", sa.Float, nullable=True),
        sa.Column("clicks", sa.Integer, default=0),
        sa.Column("impressions", sa.Integer, default=0),
        sa.Column("ctr", sa.Float, nullable=True),
        sa.Column("search_volume", sa.Integer, nullable=True),
        sa.Column("estimated_traffic", sa.Integer, nullable=True),
        sa.Column("estimated_value", sa.Float, nullable=True),
        sa.Column("intent", sa.String(50), nullable=True),
        sa.Column("difficulty", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_fact_keyword_client_id", "fact_keyword_performance", ["client_id"])
    op.create_index(
        "ix_fact_keyword_client_date",
        "fact_keyword_performance",
        ["client_id", "fact_date"],
    )

    # Fact Pipeline Daily
    op.create_table(
        "fact_pipeline_daily",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "client_id",
            sa.String(50),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fact_date", sa.Date, nullable=False),
        sa.Column("stage", sa.String(100), nullable=False),
        sa.Column("deal_count", sa.Integer, default=0),
        sa.Column("deal_count_change_7d", sa.Integer, nullable=True),
        sa.Column("total_value", sa.Float, default=0.0),
        sa.Column("weighted_value", sa.Float, default=0.0),
        sa.Column("stage_conversion_rate", sa.Float, nullable=True),
        sa.Column("avg_days_in_stage", sa.Float, nullable=True),
        sa.Column("deals_entered", sa.Integer, default=0),
        sa.Column("deals_exited", sa.Integer, default=0),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
    )
    op.create_index("ix_fact_pipeline_client_id", "fact_pipeline_daily", ["client_id"])
    op.create_index(
        "ix_fact_pipeline_client_date",
        "fact_pipeline_daily",
        ["client_id", "fact_date"],
    )


def downgrade() -> None:
    # Drop fact tables
    op.drop_table("fact_pipeline_daily")
    op.drop_table("fact_keyword_performance")
    op.drop_table("fact_traffic_daily")

    # Drop warehouse tables
    op.drop_table("raw_crm_deals")
    op.drop_table("raw_crm_contacts")
    op.drop_table("raw_gsc_queries")
    op.drop_table("raw_serp_data")
    op.drop_table("raw_ga4_events")
    op.drop_table("raw_youtube_videos")

    # Drop core tables
    op.drop_table("events")
    op.drop_table("daily_decisions")
    op.drop_table("observations")
    op.drop_table("actions")
    op.drop_table("experiments")
    op.drop_table("sync_jobs")
    op.drop_table("data_sources")
    op.drop_table("clients")

    # Drop enums
    op.execute("DROP TYPE IF EXISTS decision_status_enum")
    op.execute("DROP TYPE IF EXISTS experiment_result_enum")
    op.execute("DROP TYPE IF EXISTS experiment_status_enum")
    op.execute("DROP TYPE IF EXISTS action_type_enum")
    op.execute("DROP TYPE IF EXISTS sync_status_enum")
    op.execute("DROP TYPE IF EXISTS data_source_type_enum")
    op.execute("DROP TYPE IF EXISTS risk_tolerance_enum")
