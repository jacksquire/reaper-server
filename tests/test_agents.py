"""Tests for agent functionality."""

from unittest.mock import MagicMock, patch

import pytest

from reaper.agents.content_engine import ContentEngine, VoiceDNA
from reaper.agents.growth_engine import GrowthEngine
from reaper.agents.marketing_strategist import MarketingStrategist
from reaper.agents.orchestrator import ReaperOrchestrator


class TestGrowthEngine:
    """Test suite for Growth Engine agent."""

    def test_calculate_sample_size(self):
        """Test sample size calculation."""
        engine = GrowthEngine()

        design = engine.calculate_sample_size(
            baseline_rate=0.03,  # 3%
            mde=0.05,  # 5% relative lift
        )

        assert design.sample_size_per_variant > 0
        assert design.estimated_duration_days > 0
        assert design.baseline_rate == 0.03
        assert design.minimum_detectable_effect == 0.05

    def test_calculate_sample_size_low_traffic(self):
        """Test sample size calculation with low traffic."""
        engine = GrowthEngine()

        design = engine.calculate_sample_size(
            baseline_rate=0.001,  # 0.1%
            mde=0.10,  # 10% relative lift
        )

        # Should require larger sample size
        assert design.sample_size_per_variant > 1000
        assert design.estimated_duration_days > 10

    def test_analyze_results_significant_win(self):
        """Test statistical analysis with significant win."""
        engine = GrowthEngine()

        result = engine.analyze_results(
            control_conversions=100,
            control_visitors=5000,
            treatment_conversions=150,
            treatment_visitors=5000,
        )

        assert result.result == "significant_win"
        assert result.lift_percentage > 0
        assert result.p_value < 0.05
        assert result.confidence_interval[0] < result.confidence_interval[1]

    def test_analyze_results_inconclusive(self):
        """Test statistical analysis with inconclusive result."""
        engine = GrowthEngine()

        result = engine.analyze_results(
            control_conversions=100,
            control_visitors=5000,
            treatment_conversions=105,
            treatment_visitors=5000,
        )

        # Very small difference should be inconclusive
        assert result.result == "inconclusive"
        assert result.p_value > 0.05


class TestOrchestrator:
    """Test suite for Reaper Orchestrator agent."""

    def test_extract_json_with_markdown(self):
        """Test JSON extraction from markdown code block."""
        text = """
        Here's the analysis:

        ```json
        {"hypothesis": "Test", "score": 85}
        ```

        That's our result.
        """

        result = ReaperOrchestrator._extract_and_parse_json(text)

        assert result is not None
        assert result["hypothesis"] == "Test"
        assert result["score"] == 85

    def test_extract_json_raw(self):
        """Test JSON extraction from raw JSON."""
        text = '{"hypothesis": "Test", "score": 85}'

        result = ReaperOrchestrator._extract_and_parse_json(text)

        assert result is not None
        assert result["hypothesis"] == "Test"

    def test_extract_json_invalid(self):
        """Test JSON extraction from invalid JSON."""
        text = "Not valid JSON at all"

        result = ReaperOrchestrator._extract_and_parse_json(text)

        assert result is None


class TestContentEngine:
    """Test suite for Content Engine agent."""

    def test_extract_json_handles_voice_score(self):
        """Test JSON extraction with voice score object."""
        text = """
        ```json
        {
            "voice_score": {
                "signature_phrase_usage": 25,
                "forbidden_phrase_avoidance": 20,
                "sentence_length_match": 18,
                "formality_match": 14,
                "metaphor_usage": 13,
                "total": 90
            }
        }
        ```
        """

        result = ContentEngine._extract_and_parse_json(text)

        assert result is not None
        assert result["voice_score"]["total"] == 90

    def test_load_voice_dna_missing(self):
        """Test loading voice DNA when none exists."""
        engine = ContentEngine()

        with patch.object(engine.memory, "get_voice_dna", return_value=None):
            result = engine.load_voice_dna("nonexistent-client")

            assert result is None

    def test_load_voice_dna_exists(self):
        """Test loading voice DNA when it exists."""
        engine = ContentEngine()

        metadata = {
            "signature_phrases": ["at the end of the day", "here's the thing"],
            "forbidden_phrases": ["synergy", "leverage"],
            "formality_score": 45,
            "technicality_score": 60,
            "metaphor_domains": ["business", "sports"],
            "avg_sentence_length": 15.0,
        }

        with patch.object(engine.memory, "get_voice_dna", return_value=metadata):
            result = engine.load_voice_dna("test-client")

            assert result is not None
            assert result.signature_phrases == metadata["signature_phrases"]
            assert result.formality_score == 45


class TestMarketingStrategist:
    """Test suite for Marketing Strategist agent."""

    def test_extract_json_with_plain_code_block(self):
        """Test JSON extraction from plain code block."""
        text = """
        Analysis results:

        ```
        {"analysis_summary": "Test", "hypotheses": []}
        ```
        """

        result = MarketingStrategist._extract_and_parse_json(text)

        assert result is not None
        assert result["analysis_summary"] == "Test"

    def test_anomaly_detection_threshold(self):
        """Test anomaly detection with threshold."""
        strategist = MarketingStrategist()

        # 15% is the threshold
        assert strategist.ANOMALY_THRESHOLD == 0.15

        # Changes >= 15% should be detected
        change_15_percent = 0.15
        assert abs(change_15_percent) >= strategist.ANOMALY_THRESHOLD

        # Changes < 15% should not be detected
        change_10_percent = 0.10
        assert abs(change_10_percent) < strategist.ANOMALY_THRESHOLD
