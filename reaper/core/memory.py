"""Persistent memory system using mem0ai with Qdrant backend.

Provides semantic search for:
- Experiment learnings
- Voice DNA profiles
- Strategic context
- Cross-client patterns (anonymized)
"""

from datetime import datetime
from pathlib import Path
from typing import Any

from mem0 import Memory

from .config import settings


class ReaperMemory:
    """
    Memory system for The Reaper.

    Wraps mem0ai for persistent memory storage with type categorization
    and client namespacing.
    """

    # Memory types
    EXPERIMENT_RESULT = "experiment_result"
    VOICE_DNA = "voice_dna"
    STRATEGIC_CONTEXT = "strategic_context"
    CLIENT_PREFERENCE = "client_preference"
    CROSS_CLIENT_INSIGHT = "cross_client_insight"

    def __init__(self, storage_path: str = ".mem0"):
        """
        Initialize memory system.

        Args:
            storage_path: Path to Qdrant storage directory
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._memory: Memory | None = None

    @property
    def memory(self) -> Memory:
        """Lazy initialization of Memory instance."""
        if self._memory is None:
            config = {
                "vector_store": {
                    "provider": "qdrant",
                    "config": {
                        "collection_name": "reaper_memories",
                        "path": str(self.storage_path),
                    },
                },
            }
            self._memory = Memory.from_config(config)
        return self._memory

    def add(
        self,
        content: str,
        memory_type: str,
        client_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        Store a new memory.

        Args:
            content: Memory content text
            memory_type: Type of memory (experiment_result, voice_dna, etc.)
            client_id: Client namespace
            metadata: Additional metadata (tags, context, etc.)

        Returns:
            Memory ID string
        """
        enhanced_metadata = {
            **(metadata or {}),
            "type": memory_type,
            "client_id": client_id,
            "created_at": datetime.utcnow().isoformat(),
        }

        result = self.memory.add(
            content,
            user_id=client_id,
            metadata=enhanced_metadata,
        )

        # Extract ID from result
        if isinstance(result, dict):
            return result.get("id", result.get("memory_id", str(result)))
        elif isinstance(result, list) and len(result) > 0:
            first = result[0]
            if isinstance(first, dict):
                return first.get("id", first.get("memory_id", str(first)))
            return str(first)
        return str(result)

    def search(
        self,
        query: str,
        client_id: str,
        memory_type: str | None = None,
        limit: int = 10,
        include_cross_client: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Search memories using semantic similarity.

        Args:
            query: Search query text
            client_id: Client namespace to search within
            memory_type: Optional filter by memory type
            limit: Maximum results to return
            include_cross_client: Include anonymized cross-client insights

        Returns:
            List of matching memories with scores
        """
        # Search client-specific memories
        results = self.memory.search(
            query=query,
            user_id=client_id,
            limit=limit * 2,  # Get extra for filtering
        )

        formatted = []
        for r in results:
            metadata = r.get("metadata", {})

            # Filter by type if specified
            if memory_type and metadata.get("type") != memory_type:
                continue

            formatted.append({
                "id": r.get("id", r.get("memory_id", "")),
                "content": r.get("memory", r.get("content", "")),
                "type": metadata.get("type", ""),
                "metadata": metadata,
                "score": r.get("score", 0.0),
            })

            if len(formatted) >= limit:
                break

        # Optionally include cross-client insights
        if include_cross_client:
            cross_results = self.memory.search(
                query=query,
                user_id="__cross_client__",
                limit=3,
            )
            for r in cross_results:
                metadata = r.get("metadata", {})
                if metadata.get("type") == self.CROSS_CLIENT_INSIGHT:
                    formatted.append({
                        "id": r.get("id", ""),
                        "content": r.get("memory", ""),
                        "type": self.CROSS_CLIENT_INSIGHT,
                        "metadata": metadata,
                        "score": r.get("score", 0.0),
                    })

        return formatted

    def add_experiment_result(
        self,
        client_id: str,
        hypothesis: str,
        result: str,  # "win" | "loss" | "inconclusive"
        lift: float | None,
        confidence: float,
        context: str,
        tags: list[str],
    ) -> str:
        """
        Store an experiment result for future reference.

        Args:
            client_id: Client namespace
            hypothesis: What was tested
            result: Outcome (win/loss/inconclusive)
            lift: Percentage lift if significant
            confidence: Statistical confidence level
            context: Additional context (page, audience, etc.)
            tags: Categorization tags

        Returns:
            Memory ID
        """
        content = f"""
Experiment: {hypothesis}
Result: {result.upper()}
Lift: {f'{lift:+.1f}%' if lift else 'N/A'}
Confidence: {confidence:.0%}
Context: {context}
""".strip()

        return self.add(
            content=content,
            memory_type=self.EXPERIMENT_RESULT,
            client_id=client_id,
            metadata={
                "result": result,
                "lift": lift,
                "confidence": confidence,
                "tags": tags,
            },
        )

    def add_voice_dna(
        self,
        client_id: str,
        signature_phrases: list[str],
        forbidden_phrases: list[str],
        formality_score: int,
        technicality_score: int,
        metaphor_domains: list[str],
        avg_sentence_length: float,
    ) -> str:
        """
        Store a client's Voice DNA profile.

        Args:
            client_id: Client namespace
            signature_phrases: Characteristic phrases
            forbidden_phrases: Phrases to avoid
            formality_score: 0-100 formality level
            technicality_score: 0-100 technicality level
            metaphor_domains: Common metaphor sources
            avg_sentence_length: Average words per sentence

        Returns:
            Memory ID
        """
        content = f"""
Voice DNA Profile for {client_id}

Signature Phrases ({len(signature_phrases)}):
{chr(10).join(f'- "{p}"' for p in signature_phrases[:10])}

Forbidden Phrases:
{chr(10).join(f'- "{p}"' for p in forbidden_phrases)}

Style Metrics:
- Formality: {formality_score}/100
- Technicality: {technicality_score}/100
- Avg Sentence Length: {avg_sentence_length:.1f} words

Metaphor Domains: {', '.join(metaphor_domains)}
""".strip()

        return self.add(
            content=content,
            memory_type=self.VOICE_DNA,
            client_id=client_id,
            metadata={
                "signature_phrases": signature_phrases,
                "forbidden_phrases": forbidden_phrases,
                "formality_score": formality_score,
                "technicality_score": technicality_score,
                "metaphor_domains": metaphor_domains,
                "avg_sentence_length": avg_sentence_length,
            },
        )

    def get_voice_dna(self, client_id: str) -> dict[str, Any] | None:
        """
        Retrieve a client's Voice DNA profile.

        Args:
            client_id: Client namespace

        Returns:
            Voice DNA metadata or None
        """
        results = self.search(
            query="voice dna profile signature phrases style",
            client_id=client_id,
            memory_type=self.VOICE_DNA,
            limit=1,
        )
        if results:
            return results[0].get("metadata")
        return None

    def find_similar_experiments(
        self,
        client_id: str,
        hypothesis: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Find past experiments similar to a proposed hypothesis.

        Args:
            client_id: Client namespace
            hypothesis: Proposed hypothesis to compare
            limit: Maximum results

        Returns:
            List of similar past experiments
        """
        return self.search(
            query=hypothesis,
            client_id=client_id,
            memory_type=self.EXPERIMENT_RESULT,
            limit=limit,
            include_cross_client=True,
        )


# Global instance
_reaper_memory: ReaperMemory | None = None


def get_memory() -> ReaperMemory:
    """Get global memory instance."""
    global _reaper_memory
    if _reaper_memory is None:
        _reaper_memory = ReaperMemory()
    return _reaper_memory
