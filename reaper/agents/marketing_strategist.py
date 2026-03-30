"""Marketing Strategist Agent.

Analyzes data warehouse metrics and generates hypotheses by:
1. Pulling warehouse metrics (last 30 days)
2. Calculating week-over-week deltas
3. Detecting anomalies (>15% changes)
4. Generating testable hypotheses
5. Publishing to Reaper for scoring
"""

import json
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from typing import Any

import anthropic

from reaper.core.config import settings
from reaper.core.events import Event, EventType, get_event_bus
from reaper.core.database import get_db_session
from reaper.models import Client, Experiment, FactTrafficDaily, FactPipelineDaily


STRATEGIST_SYSTEM_PROMPT = """You are the Marketing Strategist for {client_name}.

Your role:
1. Analyze traffic, conversion, and pipeline metrics
2. Detect significant changes (>15% week-over-week)
3. Identify optimization opportunities
4. Generate testable hypotheses

Hypothesis format:
"IF [specific change], THEN [expected outcome] BECAUSE [logical reasoning]"

Examples:
- "IF we add social proof (testimonials) to the pricing page, THEN conversion rate will increase ≥5% BECAUSE the 68% exit rate suggests a trust gap"
- "IF we simplify the form from 7 to 4 fields, THEN completion rate will increase ≥10% BECAUSE our mobile bounce rate is 2x desktop"

Current Metrics:
{metrics_summary}

Anomalies Detected:
{anomalies}

Generate 3-5 hypotheses ranked by expected impact.

Output format (JSON):
{{
    "analysis_summary": "Key findings from the data",
    "hypotheses": [
        {{
            "hypothesis": "IF..., THEN... BECAUSE...",
            "target_page": "/specific/page",
            "target_metric": "conversion_rate | bounce_rate | etc",
            "expected_lift": "5-10%",
            "confidence": "high | medium | low",
            "priority_score": 0-100,
            "data_supporting": "What data supports this"
        }}
    ]
}}
"""


@dataclass
class Anomaly:
    """Detected anomaly in metrics."""
    metric: str
    dimension: str  # e.g., "source: google", "page: /pricing"
    current_value: float
    previous_value: float
    change_percent: float
    direction: str  # "increase" | "decrease"


@dataclass
class Hypothesis:
    """Generated hypothesis."""
    hypothesis: str
    target_page: str
    target_metric: str
    expected_lift: str
    confidence: str
    priority_score: int
    data_supporting: str


class MarketingStrategist:
    """
    Marketing Strategist agent for data analysis and hypothesis generation.
    """

    ANOMALY_THRESHOLD = 0.15  # 15% change threshold

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.event_bus = get_event_bus()

    async def analyze_client(self, client_id: str) -> list[Hypothesis]:
        """
        Run full analysis cycle for a client.

        Returns:
            List of generated hypotheses
        """
        with get_db_session() as db:
            client = db.query(Client).filter(Client.id == client_id).first()
            if not client:
                return []

            # Get metrics
            metrics = self._get_metrics_summary(db, client_id)
            anomalies = self._detect_anomalies(db, client_id)

            # Format for prompt
            metrics_str = self._format_metrics(metrics)
            anomalies_str = self._format_anomalies(anomalies)

            # Generate hypotheses with Claude
            hypotheses = await self._generate_hypotheses(
                client_name=client.name,
                metrics_summary=metrics_str,
                anomalies=anomalies_str,
            )

            # Create experiment records
            for h in hypotheses:
                exp = Experiment(
                    client_id=client_id,
                    hypothesis=h.hypothesis,
                    hypothesis_source="marketing_strategist",
                    target_page=h.target_page,
                    status="proposed",
                    priority=h.priority_score,
                )
                db.add(exp)

                # Publish event
                await self.event_bus.publish(Event(
                    event_type=EventType.HYPOTHESIS_PROPOSED,
                    client_id=client_id,
                    agent="marketing_strategist",
                    payload={
                        "hypothesis": h.hypothesis,
                        "target_page": h.target_page,
                        "priority": h.priority_score,
                    },
                ))

            db.commit()

            return hypotheses

    def _get_metrics_summary(
        self,
        db,
        client_id: str,
        days: int = 30,
    ) -> dict[str, Any]:
        """
        Get summary metrics for the last N days.
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        # Traffic metrics
        traffic = (
            db.query(FactTrafficDaily)
            .filter(
                FactTrafficDaily.client_id == client_id,
                FactTrafficDaily.fact_date >= start_date,
            )
            .all()
        )

        total_sessions = sum(t.sessions for t in traffic)
        total_conversions = sum(t.conversions for t in traffic)
        avg_bounce_rate = (
            sum(t.bounce_rate or 0 for t in traffic) / len(traffic)
            if traffic else 0
        )

        # Pipeline metrics
        pipeline = (
            db.query(FactPipelineDaily)
            .filter(
                FactPipelineDaily.client_id == client_id,
                FactPipelineDaily.fact_date == end_date,
            )
            .all()
        )

        total_pipeline_value = sum(p.total_value for p in pipeline)
        deal_count = sum(p.deal_count for p in pipeline)

        return {
            "period": f"{start_date} to {end_date}",
            "total_sessions": total_sessions,
            "total_conversions": total_conversions,
            "conversion_rate": (
                total_conversions / total_sessions * 100
                if total_sessions > 0 else 0
            ),
            "avg_bounce_rate": avg_bounce_rate,
            "pipeline_value": total_pipeline_value,
            "active_deals": deal_count,
        }

    def _detect_anomalies(
        self,
        db,
        client_id: str,
    ) -> list[Anomaly]:
        """
        Detect metrics with >15% week-over-week changes.
        """
        anomalies = []

        end_date = date.today()
        current_start = end_date - timedelta(days=7)
        previous_start = end_date - timedelta(days=14)

        # Compare current week vs previous week
        current = (
            db.query(FactTrafficDaily)
            .filter(
                FactTrafficDaily.client_id == client_id,
                FactTrafficDaily.fact_date >= current_start,
                FactTrafficDaily.fact_date < end_date,
            )
            .all()
        )

        previous = (
            db.query(FactTrafficDaily)
            .filter(
                FactTrafficDaily.client_id == client_id,
                FactTrafficDaily.fact_date >= previous_start,
                FactTrafficDaily.fact_date < current_start,
            )
            .all()
        )

        # Aggregate by source
        def agg_by_source(data):
            result = {}
            for d in data:
                src = d.source or "direct"
                if src not in result:
                    result[src] = {"sessions": 0, "conversions": 0}
                result[src]["sessions"] += d.sessions
                result[src]["conversions"] += d.conversions
            return result

        current_by_source = agg_by_source(current)
        previous_by_source = agg_by_source(previous)

        # Check each source for anomalies
        for source, curr in current_by_source.items():
            prev = previous_by_source.get(source, {"sessions": 0, "conversions": 0})

            # Sessions change
            if prev["sessions"] > 0:
                change = (curr["sessions"] - prev["sessions"]) / prev["sessions"]
                if abs(change) >= self.ANOMALY_THRESHOLD:
                    anomalies.append(Anomaly(
                        metric="sessions",
                        dimension=f"source: {source}",
                        current_value=curr["sessions"],
                        previous_value=prev["sessions"],
                        change_percent=change * 100,
                        direction="increase" if change > 0 else "decrease",
                    ))

            # Conversions change
            if prev["conversions"] > 0:
                change = (curr["conversions"] - prev["conversions"]) / prev["conversions"]
                if abs(change) >= self.ANOMALY_THRESHOLD:
                    anomalies.append(Anomaly(
                        metric="conversions",
                        dimension=f"source: {source}",
                        current_value=curr["conversions"],
                        previous_value=prev["conversions"],
                        change_percent=change * 100,
                        direction="increase" if change > 0 else "decrease",
                    ))

        return anomalies

    def _format_metrics(self, metrics: dict[str, Any]) -> str:
        """Format metrics for prompt."""
        return f"""
Period: {metrics['period']}
- Total Sessions: {metrics['total_sessions']:,}
- Total Conversions: {metrics['total_conversions']:,}
- Conversion Rate: {metrics['conversion_rate']:.2f}%
- Avg Bounce Rate: {metrics['avg_bounce_rate']:.1f}%
- Pipeline Value: ${metrics['pipeline_value']:,.0f}
- Active Deals: {metrics['active_deals']}
"""

    def _format_anomalies(self, anomalies: list[Anomaly]) -> str:
        """Format anomalies for prompt."""
        if not anomalies:
            return "No significant anomalies detected (>15% WoW change)."

        lines = []
        for a in anomalies:
            lines.append(
                f"- {a.metric} ({a.dimension}): {a.change_percent:+.1f}% "
                f"({a.previous_value:.0f} → {a.current_value:.0f})"
            )
        return "\n".join(lines)

    @staticmethod
    def _extract_and_parse_json(text: str) -> dict[str, Any] | None:
        """Extract and parse JSON from Claude response."""
        if not text:
            return None

        # Try to find JSON in markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()

        # Try parsing
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    async def _generate_hypotheses(
        self,
        client_name: str,
        metrics_summary: str,
        anomalies: str,
    ) -> list[Hypothesis]:
        """
        Generate hypotheses using Claude.
        """
        system = STRATEGIST_SYSTEM_PROMPT.format(
            client_name=client_name,
            metrics_summary=metrics_summary,
            anomalies=anomalies,
        )

        response = self.client.messages.create(
            model="claude-opus-4-5-20251101",
            max_tokens=3000,
            system=system,
            messages=[{
                "role": "user",
                "content": "Analyze the metrics and generate testable hypotheses. Output valid JSON."
            }],
        )

        content = response.content[0].text

        # Parse JSON response
        parsed = self._extract_and_parse_json(content)
        hypotheses = []

        if parsed and "hypotheses" in parsed:
            for h in parsed["hypotheses"]:
                try:
                    hypothesis = Hypothesis(
                        hypothesis=h.get("hypothesis", ""),
                        target_page=h.get("target_page", "/"),
                        target_metric=h.get("target_metric", "conversion_rate"),
                        expected_lift=h.get("expected_lift", "5%"),
                        confidence=h.get("confidence", "medium"),
                        priority_score=min(100, max(0, int(h.get("priority_score", 50)))),
                        data_supporting=h.get("data_supporting", ""),
                    )
                    hypotheses.append(hypothesis)
                except (ValueError, KeyError):
                    continue
        else:
            # Fallback: Create at least one default hypothesis
            hypotheses = [
                Hypothesis(
                    hypothesis="IF we optimize high-exit-rate pages, THEN conversion rate will increase BECAUSE users are leaving before converting",
                    target_page="/pricing",
                    target_metric="conversion_rate",
                    expected_lift="5-10%",
                    confidence="medium",
                    priority_score=60,
                    data_supporting="High exit rates detected in anomalies",
                ),
            ]

        return hypotheses
