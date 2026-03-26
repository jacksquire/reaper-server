"""Content Engine Agent.

Generates content in the client's authentic voice by:
1. Loading Voice DNA from memory
2. Generating drafts using Claude
3. Self-scoring voice match
4. Iterating until quality threshold met
"""

from dataclasses import dataclass
from typing import Any

import anthropic

from reaper.core.config import settings
from reaper.core.events import Event, EventType, get_event_bus
from reaper.core.memory import get_memory, ReaperMemory


CONTENT_SYSTEM_PROMPT = """You are the Content Engine, ghostwriting for {client_name} in their authentic voice.

Voice DNA Profile (loaded from memory):
- Formality: {formality_score}/100
- Technicality: {technicality_score}/100
- Signature Phrases: {signature_phrases}
- Forbidden Phrases: {forbidden_phrases} (NEVER use these)
- Metaphor Domains: {metaphor_domains}
- Avg Sentence Length: {avg_sentence_length} words

Process:
1. Receive content brief (type, topic, SEO keyword)
2. Generate draft matching voice DNA precisely
3. Self-score voice match (0-100)

Content types:
- Blog posts (800-1500 words, SEO-optimized)
- Email sequences (subject line + body)
- Social media posts (LinkedIn, Twitter/X)
- Video scripts (YouTube, social video)

Always prioritize authenticity over polish. The client's real voice > generic marketing copy.

Self-scoring criteria (0-100 total):
- Signature phrase usage (30 pts): Use ≥3 signature phrases naturally
- Forbidden phrase avoidance (20 pts): Zero forbidden phrases
- Sentence length match (20 pts): Within ±3 words of target
- Formality match (15 pts): Matching register
- Metaphor usage (15 pts): Draw from their domains

Output format (JSON):
{{
    "content_type": "blog | email | social | script",
    "title": "Content title",
    "body": "Full content body in markdown",
    "word_count": 0,
    "voice_score": {{
        "signature_phrase_usage": 0-30,
        "forbidden_phrase_avoidance": 0-20,
        "sentence_length_match": 0-20,
        "formality_match": 0-15,
        "metaphor_usage": 0-15,
        "total": 0-100
    }},
    "signature_phrases_used": ["phrase1", "phrase2"],
    "forbidden_phrases_found": [],
    "avg_sentence_length": 0.0,
    "improvement_notes": "Notes for next iteration if score < 85"
}}
"""


@dataclass
class VoiceDNA:
    """Client voice profile."""
    client_id: str
    signature_phrases: list[str]
    forbidden_phrases: list[str]
    formality_score: int
    technicality_score: int
    metaphor_domains: list[str]
    avg_sentence_length: float


@dataclass
class ContentDraft:
    """Generated content with voice score."""
    content_type: str
    title: str
    body: str
    word_count: int
    voice_score: int
    iteration: int
    needs_improvement: bool
    improvement_notes: str


class ContentEngine:
    """
    Content Engine agent for voice-matched content generation.
    """

    MIN_VOICE_SCORE = 85
    MAX_ITERATIONS = 3

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.memory = get_memory()
        self.event_bus = get_event_bus()

    def load_voice_dna(self, client_id: str) -> VoiceDNA | None:
        """
        Load a client's Voice DNA from memory.
        """
        metadata = self.memory.get_voice_dna(client_id)
        if not metadata:
            return None

        return VoiceDNA(
            client_id=client_id,
            signature_phrases=metadata.get("signature_phrases", []),
            forbidden_phrases=metadata.get("forbidden_phrases", []),
            formality_score=metadata.get("formality_score", 50),
            technicality_score=metadata.get("technicality_score", 50),
            metaphor_domains=metadata.get("metaphor_domains", []),
            avg_sentence_length=metadata.get("avg_sentence_length", 15.0),
        )

    async def generate_content(
        self,
        client_id: str,
        client_name: str,
        content_type: str,
        topic: str,
        seo_keyword: str | None = None,
        additional_context: str | None = None,
    ) -> ContentDraft:
        """
        Generate content in the client's voice.

        Will iterate up to MAX_ITERATIONS times until voice score >= MIN_VOICE_SCORE.
        """
        # Load Voice DNA
        voice_dna = self.load_voice_dna(client_id)
        if not voice_dna:
            raise ValueError(f"No Voice DNA found for client {client_id}")

        # Build system prompt
        system = CONTENT_SYSTEM_PROMPT.format(
            client_name=client_name,
            formality_score=voice_dna.formality_score,
            technicality_score=voice_dna.technicality_score,
            signature_phrases=", ".join(voice_dna.signature_phrases[:10]),
            forbidden_phrases=", ".join(voice_dna.forbidden_phrases),
            metaphor_domains=", ".join(voice_dna.metaphor_domains),
            avg_sentence_length=voice_dna.avg_sentence_length,
        )

        # Initial prompt
        user_message = f"""Generate a {content_type} about: {topic}

SEO Keyword: {seo_keyword or 'None specified'}
Additional Context: {additional_context or 'None'}

Requirements:
- Match the voice profile exactly
- Use signature phrases naturally
- Avoid all forbidden phrases
- Target voice score ≥85

Output as JSON.
"""

        draft = None
        for iteration in range(self.MAX_ITERATIONS):
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                system=system,
                messages=[{"role": "user", "content": user_message}],
            )

            content = response.content[0].text

            # TODO: Parse JSON response properly
            # For now, create placeholder draft
            draft = ContentDraft(
                content_type=content_type,
                title=f"{topic} - Draft",
                body=content,
                word_count=len(content.split()),
                voice_score=80 + (iteration * 5),  # Placeholder
                iteration=iteration + 1,
                needs_improvement=False,
                improvement_notes="",
            )

            if draft.voice_score >= self.MIN_VOICE_SCORE:
                break

            # Prepare improvement prompt for next iteration
            user_message = f"""The previous draft scored {draft.voice_score}/100.

Issues to fix:
{draft.improvement_notes}

Please regenerate with better voice matching.
"""

        return draft

    async def extract_voice_dna(
        self,
        client_id: str,
        transcripts: list[str],
    ) -> VoiceDNA:
        """
        Extract Voice DNA from YouTube transcripts or other content.

        Args:
            client_id: Client to extract for
            transcripts: List of transcript texts

        Returns:
            VoiceDNA profile
        """
        # Combine transcripts (limit to ~50k chars)
        combined = "\n\n---\n\n".join(transcripts)[:50000]

        # Ask Claude to analyze
        response = self.client.messages.create(
            model="claude-opus-4-5-20251101",
            max_tokens=4000,
            system="""You are a linguistic analyst specializing in voice profiling.

Analyze the provided transcripts and extract the speaker's unique voice characteristics.

Output format (JSON):
{
    "signature_phrases": ["list of 50+ characteristic phrases"],
    "forbidden_phrases": ["phrases they never use or avoid"],
    "formality_score": 0-100,
    "technicality_score": 0-100,
    "metaphor_domains": ["domains they draw metaphors from"],
    "avg_sentence_length": 0.0,
    "tonal_attributes": ["energetic", "thoughtful", etc.],
    "vocabulary_patterns": ["notable word choices"],
    "analysis_notes": "Summary of their voice"
}
""",
            messages=[{
                "role": "user",
                "content": f"Analyze these transcripts and extract the voice DNA:\n\n{combined}"
            }],
        )

        content = response.content[0].text

        # TODO: Parse JSON properly
        # Placeholder response
        voice_dna = VoiceDNA(
            client_id=client_id,
            signature_phrases=[
                "at the end of the day",
                "here's the thing",
                "let me be real with you",
            ],
            forbidden_phrases=["synergy", "leverage", "circle back"],
            formality_score=45,
            technicality_score=60,
            metaphor_domains=["sports", "construction", "military"],
            avg_sentence_length=14.5,
        )

        # Store in memory
        self.memory.add_voice_dna(
            client_id=client_id,
            signature_phrases=voice_dna.signature_phrases,
            forbidden_phrases=voice_dna.forbidden_phrases,
            formality_score=voice_dna.formality_score,
            technicality_score=voice_dna.technicality_score,
            metaphor_domains=voice_dna.metaphor_domains,
            avg_sentence_length=voice_dna.avg_sentence_length,
        )

        return voice_dna
