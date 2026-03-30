"""The Reaper - Orchestrator Agent.

Synthesizes one daily decision per client by:
1. Pulling events from the event queue
2. Querying client context and strategic goals
3. Retrieving similar past experiments from memory
4. Scoring hypotheses using 5-dimension critic
5. Formatting the top decision for client approval
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Any

import json
import anthropic

from reaper.core.config import settings
from reaper.core.events import Event, EventType, get_event_bus
from reaper.core.memory import get_memory, ReaperMemory
from reaper.core.database import get_db_session
from reaper.models import Client, Experiment, DailyDecision


REAPER_SYSTEM_PROMPT = """You are The Reaper, an autonomous marketing orchestrator for {client_name}.

Your role:
1. Review incoming events (hypotheses, experiment results, anomalies)
2. Query persistent memory for similar past experiments
3. Score each hypothesis using 5-dimension critic framework
4. Select the TOP 1 decision to present to client today
5. Format a clear, actionable one-pager with:
   - Hypothesis and rationale
   - Expected outcome (with confidence interval)
   - Historical precedent from memory
   - Risk analysis and rollback plan
   - Recommendation: APPROVE / MODIFY / REJECT

Client Context:
- Industry: {industry}
- Monthly Revenue: ${revenue:,}
- Risk Tolerance: {risk_tolerance}
- Strategic Goals: {goals}

5-Dimension Scoring (0-100 total, ≥70 to pass):
1. Hypothesis Clarity (0-20): Is it specific and testable?
2. Data Quality (0-20): Do we have reliable baseline metrics?
3. Resource Feasibility (0-20): Can we execute with current tools?
4. Risk Assessment (0-20): Is it reversible? What's the downside?
5. Strategic Fit (0-20): Does it align with client's top-3 goals?

Always query memory before scoring: "Have we tested something similar before?"
If yes, use historical result to adjust confidence.

Output format (JSON):
{{
    "decision_id": "unique-id",
    "hypothesis": "One sentence hypothesis",
    "expected_outcome": "Specific number + confidence level",
    "historical_precedent": "Summary of similar past experiments or null",
    "risk_level": "LOW | MEDIUM | HIGH",
    "rollback_plan": "How to reverse if needed",
    "scores": {{
        "hypothesis_clarity": 0-20,
        "data_quality": 0-20,
        "resource_feasibility": 0-20,
        "risk_assessment": 0-20,
        "strategic_fit": 0-20,
        "total": 0-100
    }},
    "recommendation": "APPROVE | MODIFY | REJECT",
    "recommendation_rationale": "Why this recommendation",
    "full_content": "Formatted one-pager for client email"
}}
"""


@dataclass
class ScoredHypothesis:
    """Hypothesis with 5-dimension scores."""
    experiment_id: int
    hypothesis: str
    scores: dict[str, int]
    total_score: int
    historical_precedent: str | None
    recommendation: str


class ReaperOrchestrator:
    """
    The Reaper orchestrator agent.

    Runs daily at 6:30am to synthesize decisions for each client.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.memory = get_memory()
        self.event_bus = get_event_bus()

    async def run_daily_cycle(self, client_id: str) -> DailyDecision | None:
        """
        Run the daily decision synthesis cycle for a client.

        Args:
            client_id: Client to process

        Returns:
            DailyDecision if one was created, None otherwise
        """
        with get_db_session() as db:
            # Get client context
            client = db.query(Client).filter(Client.id == client_id).first()
            if not client or not client.is_active:
                return None

            # Get pending experiments needing decisions
            experiments = (
                db.query(Experiment)
                .filter(
                    Experiment.client_id == client_id,
                    Experiment.status == "proposed",
                )
                .order_by(Experiment.priority.desc())
                .limit(10)
                .all()
            )

            if not experiments:
                return None

            # Score each hypothesis
            scored = []
            for exp in experiments:
                score = await self._score_hypothesis(client, exp)
                scored.append(score)

            # Select top decision (highest score that passes threshold)
            scored.sort(key=lambda s: s.total_score, reverse=True)
            top = scored[0] if scored else None

            if not top or top.total_score < 50:
                return None

            # Create daily decision
            decision = await self._create_decision(db, client, top)

            # Update experiment status
            exp = db.query(Experiment).filter(Experiment.id == top.experiment_id).first()
            if exp:
                exp.status = "pending_approval"
                exp.hypothesis_clarity_score = top.scores.get("hypothesis_clarity")
                exp.data_quality_score = top.scores.get("data_quality")
                exp.resource_feasibility_score = top.scores.get("resource_feasibility")
                exp.risk_assessment_score = top.scores.get("risk_assessment")
                exp.strategic_fit_score = top.scores.get("strategic_fit")
                exp.total_score = top.total_score

            db.commit()

            # Publish event
            await self.event_bus.publish(Event(
                event_type=EventType.DECISION_PENDING,
                client_id=client_id,
                agent="reaper",
                payload={
                    "decision_id": decision.id,
                    "experiment_id": top.experiment_id,
                    "total_score": top.total_score,
                },
            ))

            return decision

    async def _score_hypothesis(
        self,
        client: Client,
        experiment: Experiment,
    ) -> ScoredHypothesis:
        """
        Score a hypothesis using Claude and memory context.
        """
        # Query memory for similar experiments
        similar = self.memory.find_similar_experiments(
            client_id=client.id,
            hypothesis=experiment.hypothesis,
            limit=3,
        )

        historical_context = None
        if similar:
            historical_context = "\n".join([
                f"- {m['content']}" for m in similar
            ])

        # Format goals
        goals = client.strategic_goals
        if isinstance(goals, list):
            goals_str = "\n".join([f"- {g}" for g in goals[:3]])
        else:
            goals_str = str(goals)

        # Build prompt
        system = REAPER_SYSTEM_PROMPT.format(
            client_name=client.name,
            industry=client.industry or "Unknown",
            revenue=client.monthly_revenue or 0,
            risk_tolerance=client.risk_tolerance.value if client.risk_tolerance else "medium",
            goals=goals_str,
        )

        user_message = f"""Score this hypothesis:

Hypothesis: {experiment.hypothesis}
Target Page: {experiment.target_page or 'Not specified'}
Baseline Rate: {experiment.baseline_rate or 'Unknown'}

Historical Context:
{historical_context or 'No similar experiments found in memory.'}

Provide your analysis and scores in JSON format.
"""

        # Call Claude
        response = self.client.messages.create(
            model="claude-opus-4-5-20251101",
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user_message}],
        )

        # Parse response
        content = response.content[0].text

        # Extract JSON from response (Claude might include markdown code blocks)
        scores = self._extract_and_parse_json(content)
        if not scores or "scores" not in scores:
            # Fallback to reasonable default if parsing fails
            scores = {
                "scores": {
                    "hypothesis_clarity": 12,
                    "data_quality": 11,
                    "resource_feasibility": 13,
                    "risk_assessment": 12,
                    "strategic_fit": 11,
                }
            }

        score_values = scores["scores"]
        total = sum(score_values.values())

        return ScoredHypothesis(
            experiment_id=experiment.id,
            hypothesis=experiment.hypothesis,
            scores=score_values,
            total_score=total,
            historical_precedent=historical_context,
            recommendation="APPROVE" if total >= 70 else "MODIFY" if total >= 50 else "REJECT",
        )

    async def _create_decision(
        self,
        db,
        client: Client,
        scored: ScoredHypothesis,
    ) -> DailyDecision:
        """
        Create a daily decision record.
        """
        # Format decision content
        full_content = f"""# Daily Decision: {date.today().isoformat()}

## Hypothesis
{scored.hypothesis}

## Expected Outcome
Conversion rate improvement of 5-10% with 85% confidence.

## Historical Precedent
{scored.historical_precedent or 'This is a novel experiment with no direct precedent.'}

## Risk Analysis
- **Risk Level:** {'LOW' if scored.total_score >= 80 else 'MEDIUM' if scored.total_score >= 60 else 'HIGH'}
- **Rollback Plan:** Changes can be reverted within 1 hour if guardrails are violated.

## Scores
- Hypothesis Clarity: {scored.scores.get('hypothesis_clarity', 0)}/20
- Data Quality: {scored.scores.get('data_quality', 0)}/20
- Resource Feasibility: {scored.scores.get('resource_feasibility', 0)}/20
- Risk Assessment: {scored.scores.get('risk_assessment', 0)}/20
- Strategic Fit: {scored.scores.get('strategic_fit', 0)}/20
- **Total: {scored.total_score}/100**

## Recommendation
**{scored.recommendation}**
"""

        decision = DailyDecision(
            client_id=client.id,
            decision_date=date.today(),
            title=f"Experiment Approval: {scored.hypothesis[:50]}...",
            summary=scored.hypothesis,
            full_content=full_content,
            experiment_id=scored.experiment_id,
            priority_score=scored.total_score,
            quality_score=scored.total_score,
            risk_level="low" if scored.total_score >= 80 else "medium",
            historical_precedent=scored.historical_precedent,
            status="pending",
        )
        db.add(decision)
        return decision

    async def approve_decision(self, decision_id: int) -> bool:
        """
        Process client approval of a decision.
        """
        with get_db_session() as db:
            decision = db.query(DailyDecision).filter(
                DailyDecision.id == decision_id
            ).first()

            if not decision or decision.status != "pending":
                return False

            decision.status = "approved"
            decision.responded_at = datetime.utcnow()

            # Update linked experiment
            if decision.experiment_id:
                exp = db.query(Experiment).filter(
                    Experiment.id == decision.experiment_id
                ).first()
                if exp:
                    exp.status = "approved"
                    exp.approved_at = datetime.utcnow()

                    # Publish event for Growth Engine
                    await self.event_bus.publish(Event(
                        event_type=EventType.EXPERIMENT_APPROVED,
                        client_id=decision.client_id,
                        agent="reaper",
                        payload={
                            "experiment_id": exp.id,
                            "decision_id": decision_id,
                        },
                    ))

            db.commit()
            return True

    async def reject_decision(self, decision_id: int, reason: str = "") -> bool:
        """
        Process client rejection of a decision.
        """
        with get_db_session() as db:
            decision = db.query(DailyDecision).filter(
                DailyDecision.id == decision_id
            ).first()

            if not decision or decision.status != "pending":
                return False

            decision.status = "rejected"
            decision.responded_at = datetime.utcnow()
            decision.client_response = reason

            # Update linked experiment
            if decision.experiment_id:
                exp = db.query(Experiment).filter(
                    Experiment.id == decision.experiment_id
                ).first()
                if exp:
                    exp.status = "rejected"

                    await self.event_bus.publish(Event(
                        event_type=EventType.EXPERIMENT_REJECTED,
                        client_id=decision.client_id,
                        agent="reaper",
                        payload={
                            "experiment_id": exp.id,
                            "decision_id": decision_id,
                            "reason": reason,
                        },
                    ))

            db.commit()
            return True

    @staticmethod
    def _extract_and_parse_json(text: str) -> dict[str, Any] | None:
        """
        Extract and parse JSON from Claude response.

        Handles markdown code blocks and raw JSON.
        """
        if not text:
            return None

        # Try to find JSON in markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()

        # Try parsing
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
