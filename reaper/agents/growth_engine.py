"""Growth Engine Agent.

Designs, deploys, and analyzes A/B tests by:
1. Calculating sample size and statistical design
2. Deploying variants via WordPress/email/ads
3. Monitoring guardrail metrics daily
4. Running statistical analysis at sample size
5. Capturing learnings to memory
"""

import json
import math
from dataclasses import dataclass
from datetime import datetime, date
from typing import Any

import anthropic
from scipy import stats

from reaper.core.config import settings
from reaper.core.events import Event, EventType, get_event_bus
from reaper.core.memory import get_memory, ReaperMemory
from reaper.core.database import get_db_session
from reaper.models import Experiment, Action, Observation


@dataclass
class StatisticalDesign:
    """Statistical design for an experiment."""
    sample_size_per_variant: int
    estimated_duration_days: int
    baseline_rate: float
    minimum_detectable_effect: float
    alpha: float = 0.05
    power: float = 0.80


@dataclass
class ExperimentResult:
    """Result of statistical analysis."""
    result: str  # significant_win, significant_loss, inconclusive
    lift_percentage: float
    p_value: float
    confidence_interval: tuple[float, float]
    control_rate: float
    treatment_rate: float


class GrowthEngine:
    """
    Growth Engine agent for A/B test lifecycle.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.memory = get_memory()
        self.event_bus = get_event_bus()

    def calculate_sample_size(
        self,
        baseline_rate: float,
        mde: float = 0.05,
        alpha: float = 0.05,
        power: float = 0.80,
    ) -> StatisticalDesign:
        """
        Calculate required sample size per variant.

        Uses normal approximation for proportions.

        Args:
            baseline_rate: Current conversion rate (e.g., 0.03 for 3%)
            mde: Minimum detectable effect as decimal (0.05 = 5% relative lift)
            alpha: Significance level (Type I error rate)
            power: Statistical power (1 - Type II error rate)

        Returns:
            StatisticalDesign with sample size and duration estimate
        """
        # Expected treatment rate
        p1 = baseline_rate
        p2 = baseline_rate * (1 + mde)  # e.g., 3% * 1.05 = 3.15%

        # Pooled proportion
        p_pooled = (p1 + p2) / 2

        # Z-scores
        z_alpha = stats.norm.ppf(1 - alpha / 2)  # Two-tailed
        z_beta = stats.norm.ppf(power)

        # Sample size formula
        numerator = (
            (z_alpha * math.sqrt(2 * p_pooled * (1 - p_pooled))) +
            (z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)))
        ) ** 2
        denominator = (p2 - p1) ** 2

        n = math.ceil(numerator / denominator)

        # Estimate duration (assume 100 conversions/day baseline)
        estimated_daily_traffic = 100 / baseline_rate if baseline_rate > 0 else 1000
        duration_days = math.ceil((2 * n) / estimated_daily_traffic)

        return StatisticalDesign(
            sample_size_per_variant=n,
            estimated_duration_days=duration_days,
            baseline_rate=baseline_rate,
            minimum_detectable_effect=mde,
            alpha=alpha,
            power=power,
        )

    async def deploy_experiment(self, experiment_id: int) -> bool:
        """
        Deploy an approved experiment.

        Args:
            experiment_id: Experiment to deploy

        Returns:
            True if deployment successful
        """
        with get_db_session() as db:
            experiment = db.query(Experiment).filter(
                Experiment.id == experiment_id,
                Experiment.status == "approved",
            ).first()

            if not experiment:
                return False

            # Calculate statistical design if not set
            if not experiment.required_sample_size:
                baseline = experiment.baseline_rate or 0.03
                design = self.calculate_sample_size(
                    baseline_rate=baseline,
                    mde=experiment.minimum_detectable_effect or 0.05,
                )
                experiment.required_sample_size = design.sample_size_per_variant
                experiment.estimated_duration_days = design.estimated_duration_days

            experiment.status = "deploying"
            db.commit()

            # TODO: Deploy variant via appropriate integration
            # For now, create action record
            action = Action(
                experiment_id=experiment.id,
                client_id=experiment.client_id,
                action_type="cta_update",
                variant="treatment",
                description=f"Deploy variant for: {experiment.hypothesis[:100]}",
                target_url=experiment.target_page,
                is_deployed=True,
                deployed_at=datetime.utcnow(),
            )
            db.add(action)

            experiment.status = "running"
            experiment.started_at = datetime.utcnow()
            db.commit()

            # Publish event
            await self.event_bus.publish(Event(
                event_type=EventType.EXPERIMENT_DEPLOYED,
                client_id=experiment.client_id,
                agent="growth_engine",
                payload={
                    "experiment_id": experiment.id,
                    "sample_size_required": experiment.required_sample_size,
                    "estimated_days": experiment.estimated_duration_days,
                },
            ))

            return True

    async def check_guardrails(self, experiment_id: int) -> bool:
        """
        Check if guardrail metrics are violated.

        Returns True if experiment should continue, False if violated.
        """
        with get_db_session() as db:
            experiment = db.query(Experiment).filter(
                Experiment.id == experiment_id,
                Experiment.status == "running",
            ).first()

            if not experiment:
                return True

            guardrails = experiment.guardrail_metrics or {}
            if not guardrails:
                return True

            # Get latest observation
            latest = (
                db.query(Observation)
                .filter(
                    Observation.experiment_id == experiment_id,
                    Observation.variant == "treatment",
                )
                .order_by(Observation.observation_date.desc())
                .first()
            )

            if not latest:
                return True

            # Check each guardrail
            violated = False

            if "bounce_rate_max" in guardrails:
                if latest.bounce_rate and latest.bounce_rate > guardrails["bounce_rate_max"]:
                    violated = True

            if "exit_rate_max" in guardrails:
                if latest.exit_rate and latest.exit_rate > guardrails["exit_rate_max"]:
                    violated = True

            if violated:
                experiment.guardrail_violated = True
                experiment.status = "concluded"
                experiment.result = "guardrail_violated"
                experiment.concluded_at = datetime.utcnow()
                db.commit()

                await self.event_bus.publish(Event(
                    event_type=EventType.GUARDRAIL_VIOLATED,
                    client_id=experiment.client_id,
                    agent="growth_engine",
                    payload={
                        "experiment_id": experiment.id,
                        "guardrails": guardrails,
                    },
                ))

                return False

            return True

    def analyze_results(
        self,
        control_conversions: int,
        control_visitors: int,
        treatment_conversions: int,
        treatment_visitors: int,
    ) -> ExperimentResult:
        """
        Run statistical analysis on experiment results.

        Uses z-test for proportions.
        """
        # Calculate rates
        control_rate = control_conversions / control_visitors if control_visitors > 0 else 0
        treatment_rate = treatment_conversions / treatment_visitors if treatment_visitors > 0 else 0

        # Lift
        lift = ((treatment_rate - control_rate) / control_rate * 100) if control_rate > 0 else 0

        # Pooled proportion
        total_conversions = control_conversions + treatment_conversions
        total_visitors = control_visitors + treatment_visitors
        pooled_rate = total_conversions / total_visitors if total_visitors > 0 else 0

        # Standard error
        se = math.sqrt(
            pooled_rate * (1 - pooled_rate) * (1/control_visitors + 1/treatment_visitors)
        ) if control_visitors > 0 and treatment_visitors > 0 else 0

        # Z-score and p-value
        if se > 0:
            z = (treatment_rate - control_rate) / se
            p_value = 2 * (1 - stats.norm.cdf(abs(z)))  # Two-tailed
        else:
            z = 0
            p_value = 1.0

        # Confidence interval for difference
        ci_margin = 1.96 * se
        ci_low = (treatment_rate - control_rate - ci_margin) * 100
        ci_high = (treatment_rate - control_rate + ci_margin) * 100

        # Determine result
        if p_value < 0.05:
            if lift > 0:
                result = "significant_win"
            else:
                result = "significant_loss"
        else:
            result = "inconclusive"

        return ExperimentResult(
            result=result,
            lift_percentage=lift,
            p_value=p_value,
            confidence_interval=(ci_low, ci_high),
            control_rate=control_rate,
            treatment_rate=treatment_rate,
        )

    async def conclude_experiment(self, experiment_id: int) -> bool:
        """
        Conclude an experiment and capture learnings.
        """
        with get_db_session() as db:
            experiment = db.query(Experiment).filter(
                Experiment.id == experiment_id,
                Experiment.status == "running",
            ).first()

            if not experiment:
                return False

            # Aggregate observations
            control_obs = (
                db.query(Observation)
                .filter(
                    Observation.experiment_id == experiment_id,
                    Observation.variant == "control",
                )
                .all()
            )
            treatment_obs = (
                db.query(Observation)
                .filter(
                    Observation.experiment_id == experiment_id,
                    Observation.variant == "treatment",
                )
                .all()
            )

            control_conversions = sum(o.conversions for o in control_obs)
            control_visitors = sum(o.sessions for o in control_obs)
            treatment_conversions = sum(o.conversions for o in treatment_obs)
            treatment_visitors = sum(o.sessions for o in treatment_obs)

            # Analyze
            result = self.analyze_results(
                control_conversions=control_conversions,
                control_visitors=control_visitors,
                treatment_conversions=treatment_conversions,
                treatment_visitors=treatment_visitors,
            )

            # Update experiment
            experiment.status = "concluded"
            experiment.result = result.result
            experiment.lift_percentage = result.lift_percentage
            experiment.p_value = result.p_value
            experiment.confidence_interval = {
                "low": result.confidence_interval[0],
                "high": result.confidence_interval[1],
            }
            experiment.concluded_at = datetime.utcnow()
            experiment.current_sample_size = control_visitors + treatment_visitors

            db.commit()

            # Capture learning to memory
            try:
                self.memory.add_experiment_result(
                    client_id=experiment.client_id,
                    hypothesis=experiment.hypothesis,
                    result=result.result.replace("significant_", ""),
                    lift=result.lift_percentage if result.result != "inconclusive" else None,
                    confidence=1 - result.p_value,
                    context=f"Page: {experiment.target_page}",
                    tags=["experiment", experiment.target_element or "unknown"],
                )
            except Exception as e:
                # Log but don't fail if memory storage has issues
                print(f"Warning: Failed to store experiment result in memory: {e}")

            # Publish event
            await self.event_bus.publish(Event(
                event_type=EventType.EXPERIMENT_CONCLUDED,
                client_id=experiment.client_id,
                agent="growth_engine",
                payload={
                    "experiment_id": experiment.id,
                    "result": result.result,
                    "lift": result.lift_percentage,
                    "p_value": result.p_value,
                },
            ))

            return True
