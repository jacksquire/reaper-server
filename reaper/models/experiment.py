"""Experiment, action, and decision models."""

from datetime import datetime, date
from enum import Enum
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from reaper.core.database import Base


class ExperimentStatus(str, Enum):
    """Experiment lifecycle status."""
    PROPOSED = "proposed"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEPLOYING = "deploying"
    RUNNING = "running"
    PAUSED = "paused"
    ANALYZING = "analyzing"
    CONCLUDED = "concluded"
    CANCELLED = "cancelled"


class ExperimentResult(str, Enum):
    """Experiment outcome."""
    PENDING = "pending"
    SIGNIFICANT_WIN = "significant_win"
    SIGNIFICANT_LOSS = "significant_loss"
    INCONCLUSIVE = "inconclusive"
    GUARDRAIL_VIOLATED = "guardrail_violated"


class ActionType(str, Enum):
    """Types of deployed actions."""
    CTA_UPDATE = "cta_update"
    PAGE_VARIANT = "page_variant"
    EMAIL_SEND = "email_send"
    AD_CREATIVE = "ad_creative"
    CONTENT_PUBLISH = "content_publish"


class DecisionStatus(str, Enum):
    """Daily decision status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"
    EXPIRED = "expired"


class Experiment(Base):
    """
    A/B test or experiment definition.
    """
    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Hypothesis
    hypothesis: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="IF [change], THEN [expected outcome] BECAUSE [logic]",
    )
    hypothesis_source: Mapped[str] = mapped_column(
        String(50),
        default="marketing_strategist",
        comment="Agent that proposed this hypothesis",
    )

    # Target
    target_page: Mapped[str] = mapped_column(String(500), nullable=True)
    target_element: Mapped[str] = mapped_column(String(255), nullable=True)

    # Status
    status: Mapped[ExperimentStatus] = mapped_column(
        SQLEnum(ExperimentStatus),
        default=ExperimentStatus.PROPOSED,
    )
    result: Mapped[ExperimentResult] = mapped_column(
        SQLEnum(ExperimentResult),
        default=ExperimentResult.PENDING,
    )

    # Variants
    variants: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        comment="Variant configurations: {control: {...}, treatment: {...}}",
    )
    traffic_split: Mapped[dict[str, float]] = mapped_column(
        JSONB,
        default={"control": 0.5, "treatment": 0.5},
    )

    # Statistical design
    baseline_rate: Mapped[float] = mapped_column(Float, nullable=True)
    minimum_detectable_effect: Mapped[float] = mapped_column(
        Float,
        default=0.05,
        comment="MDE as decimal (0.05 = 5%)",
    )
    required_sample_size: Mapped[int] = mapped_column(Integer, nullable=True)
    current_sample_size: Mapped[int] = mapped_column(Integer, default=0)
    estimated_duration_days: Mapped[int] = mapped_column(Integer, nullable=True)

    # Guardrails
    guardrail_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        comment="Metrics that must not degrade (bounce_rate_max, etc.)",
    )
    guardrail_violated: Mapped[bool] = mapped_column(Boolean, default=False)

    # Results
    lift_percentage: Mapped[float] = mapped_column(Float, nullable=True)
    p_value: Mapped[float] = mapped_column(Float, nullable=True)
    confidence_interval: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=True)
    statistical_power: Mapped[float] = mapped_column(Float, nullable=True)

    # Scoring (5-dimension critic)
    hypothesis_clarity_score: Mapped[int] = mapped_column(Integer, nullable=True)
    data_quality_score: Mapped[int] = mapped_column(Integer, nullable=True)
    resource_feasibility_score: Mapped[int] = mapped_column(Integer, nullable=True)
    risk_assessment_score: Mapped[int] = mapped_column(Integer, nullable=True)
    strategic_fit_score: Mapped[int] = mapped_column(Integer, nullable=True)
    total_score: Mapped[int] = mapped_column(Integer, nullable=True)

    # Priority
    priority: Mapped[int] = mapped_column(
        Integer,
        default=50,
        comment="0-100, higher is more urgent",
    )

    # Timing
    proposed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    approved_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    concluded_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="experiments")
    actions: Mapped[list["Action"]] = relationship(
        "Action",
        back_populates="experiment",
        cascade="all, delete-orphan",
    )
    observations: Mapped[list["Observation"]] = relationship(
        "Observation",
        back_populates="experiment",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Experiment {self.id}: {self.status.value}>"


class Action(Base):
    """
    Deployed change for an experiment.
    """
    __tablename__ = "actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
    )
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Action details
    action_type: Mapped[ActionType] = mapped_column(SQLEnum(ActionType), nullable=False)
    variant: Mapped[str] = mapped_column(String(50), default="treatment")
    description: Mapped[str] = mapped_column(Text, nullable=True)

    # Deployment target
    target_url: Mapped[str] = mapped_column(String(500), nullable=True)
    target_element_id: Mapped[str] = mapped_column(String(255), nullable=True)

    # Before/after state
    previous_state: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)
    new_state: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=True)

    # Deployment status
    is_deployed: Mapped[bool] = mapped_column(Boolean, default=False)
    deployed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    rolled_back_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # External reference
    external_id: Mapped[str] = mapped_column(
        String(255),
        nullable=True,
        comment="WordPress post ID, email campaign ID, etc.",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    experiment: Mapped["Experiment"] = relationship("Experiment", back_populates="actions")

    def __repr__(self) -> str:
        return f"<Action {self.id}: {self.action_type.value}>"


class Observation(Base):
    """
    Daily metrics observation for an experiment.
    """
    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
    )
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )
    observation_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Variant metrics
    variant: Mapped[str] = mapped_column(String(50), nullable=False)

    # Traffic
    sessions: Mapped[int] = mapped_column(Integer, default=0)
    unique_visitors: Mapped[int] = mapped_column(Integer, default=0)

    # Primary metric (usually conversions)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    conversion_rate: Mapped[float] = mapped_column(Float, nullable=True)

    # Revenue (if applicable)
    revenue: Mapped[float] = mapped_column(Float, nullable=True)

    # Guardrail metrics
    bounce_rate: Mapped[float] = mapped_column(Float, nullable=True)
    avg_time_on_page: Mapped[float] = mapped_column(Float, nullable=True)
    exit_rate: Mapped[float] = mapped_column(Float, nullable=True)

    # Additional metrics
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    experiment: Mapped["Experiment"] = relationship(
        "Experiment",
        back_populates="observations",
    )

    def __repr__(self) -> str:
        return f"<Observation {self.id}: {self.observation_date} {self.variant}>"


class DailyDecision(Base):
    """
    Client approval queue for daily decisions.
    """
    __tablename__ = "daily_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Decision content
    decision_date: Mapped[date] = mapped_column(Date, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    full_content: Mapped[str] = mapped_column(Text, nullable=False)

    # Linked entity
    experiment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("experiments.id", ondelete="SET NULL"),
        nullable=True,
    )
    decision_type: Mapped[str] = mapped_column(
        String(50),
        default="experiment_approval",
        comment="experiment_approval, content_review, strategy_change",
    )

    # Scoring
    priority_score: Mapped[int] = mapped_column(Integer, default=50)
    quality_score: Mapped[int] = mapped_column(Integer, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="medium")

    # Historical context
    historical_precedent: Mapped[str] = mapped_column(Text, nullable=True)
    memory_references: Mapped[list[str]] = mapped_column(JSONB, default=list)

    # Status
    status: Mapped[DecisionStatus] = mapped_column(
        SQLEnum(DecisionStatus),
        default=DecisionStatus.PENDING,
    )
    client_response: Mapped[str] = mapped_column(Text, nullable=True)

    # Notification
    email_sent_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    email_opened_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    responded_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Auto-approval
    auto_approve_after: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        comment="Auto-approve if no response by this time",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="daily_decisions")

    def __repr__(self) -> str:
        return f"<DailyDecision {self.id}: {self.decision_date} {self.status.value}>"


# Forward reference
from .client import Client
