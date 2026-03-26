#!/usr/bin/env python3
"""Test event bus functionality."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.events import Event, EventType, get_event_bus


async def main():
    print("Testing event bus...")

    event_bus = get_event_bus()

    # Track received events
    received = []

    async def handler(event: Event):
        print(f"  Received event: {event.event_type.value}")
        received.append(event)

    # Subscribe to test event
    event_bus.subscribe(EventType.HYPOTHESIS_PROPOSED, handler)

    # Connect and start listening
    await event_bus.connect()
    await event_bus.start_listening()

    # Publish test event
    test_event = Event(
        event_type=EventType.HYPOTHESIS_PROPOSED,
        client_id="test_client",
        agent="test_script",
        payload={
            "hypothesis": "Test hypothesis",
            "priority": 50,
        },
    )

    print(f"Publishing event: {test_event.event_id}")
    await event_bus.publish(test_event)

    # Wait for event to be processed
    await asyncio.sleep(1)

    # Stop listening
    await event_bus.stop_listening()
    await event_bus.disconnect()

    if received:
        print("✓ Event bus test successful!")
        print(f"  Events received: {len(received)}")
        return 0
    else:
        print("✗ No events received!")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
