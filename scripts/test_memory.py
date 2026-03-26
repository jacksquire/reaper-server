#!/usr/bin/env python3
"""Test memory system functionality."""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.memory import ReaperMemory


def main():
    print("Testing memory system...")

    # Use temp storage for testing
    memory = ReaperMemory(storage_path="/tmp/reaper_test_mem0")

    # Test adding experiment result
    print("\n1. Testing experiment result storage...")
    memory_id = memory.add_experiment_result(
        client_id="test_client",
        hypothesis="IF we add testimonials, THEN conversion will increase",
        result="win",
        lift=8.5,
        confidence=0.95,
        context="Pricing page test",
        tags=["testimonials", "pricing", "trust"],
    )
    print(f"   ✓ Added experiment result: {memory_id}")

    # Test adding voice DNA
    print("\n2. Testing Voice DNA storage...")
    voice_id = memory.add_voice_dna(
        client_id="test_client",
        signature_phrases=["at the end of the day", "here's the thing", "let me be real"],
        forbidden_phrases=["synergy", "leverage", "circle back"],
        formality_score=45,
        technicality_score=60,
        metaphor_domains=["sports", "construction"],
        avg_sentence_length=14.5,
    )
    print(f"   ✓ Added Voice DNA: {voice_id}")

    # Test search
    print("\n3. Testing semantic search...")
    results = memory.search(
        query="testimonials trust conversion",
        client_id="test_client",
        limit=5,
    )
    print(f"   ✓ Found {len(results)} results")
    for r in results[:2]:
        print(f"      - Score {r['score']:.3f}: {r['content'][:50]}...")

    # Test finding similar experiments
    print("\n4. Testing similar experiment search...")
    similar = memory.find_similar_experiments(
        client_id="test_client",
        hypothesis="IF we add customer reviews, THEN conversion will increase",
        limit=3,
    )
    print(f"   ✓ Found {len(similar)} similar experiments")

    # Test Voice DNA retrieval
    print("\n5. Testing Voice DNA retrieval...")
    voice_dna = memory.get_voice_dna("test_client")
    if voice_dna:
        print(f"   ✓ Retrieved Voice DNA:")
        print(f"      - Formality: {voice_dna.get('formality_score')}/100")
        print(f"      - Phrases: {len(voice_dna.get('signature_phrases', []))} stored")
    else:
        print("   ⚠ No Voice DNA found")

    print("\n✓ Memory system test complete!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
