#!/usr/bin/env python3
"""
Add data sources (YouTube, GA4, Attio) to a client.

Usage:
    python scripts/add_data_source.py <client_id>
    # Interactive mode

Or:
    python scripts/add_data_source.py <client_id> --source youtube --external-id UCxxxxxxxx
"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client, DataSource


def interactive_add(client_id: str):
    """Interactively add data sources for a client."""
    print("\n" + "=" * 60)
    print(f"  Add Data Sources for {client_id}")
    print("=" * 60 + "\n")

    # Verify client exists
    with get_db_session() as db:
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            print(f"❌ Client '{client_id}' not found")
            return

    sources = []

    # Ask for each source type
    print("Which data sources do you want to add?")
    print("  1. YouTube")
    print("  2. GA4 (Google Analytics 4)")
    print("  3. Attio CRM")
    print("  0. Skip\n")

    while True:
        choice = input("Select source (1-3, or 0 to continue): ").strip()

        if choice == "0":
            break
        elif choice == "1":
            yt_channel = input("YouTube Channel ID (UCxxxxxxxx): ").strip()
            if yt_channel:
                sources.append(("youtube", yt_channel))
                print(f"✓ YouTube added")

        elif choice == "2":
            ga4_prop = input("GA4 Property ID (numeric): ").strip()
            if ga4_prop:
                sources.append(("ga4", ga4_prop))
                print(f"✓ GA4 added")

        elif choice == "3":
            sources.append(("attio", client_id))
            print(f"✓ Attio added")

        else:
            print("❌ Invalid choice")

    if not sources:
        print("❌ No sources selected")
        return

    # Confirm
    print("\n" + "=" * 60)
    print("  Confirm Data Sources")
    print("=" * 60)
    for source_type, external_id in sources:
        print(f"  • {source_type.upper():<10} ({external_id})")
    print("=" * 60 + "\n")

    confirm = input("Create these data sources? (yes/no): ").strip().lower()
    if confirm not in ("yes", "y"):
        print("❌ Cancelled")
        return

    # Add sources
    for source_type, external_id in sources:
        add_data_source_to_db(client_id, source_type, external_id)


def add_data_source_to_db(
    client_id: str,
    source_type: str,
    external_id: str,
):
    """Add a data source to the database."""
    try:
        with get_db_session() as db:
            # Verify client exists
            client = db.query(Client).filter(Client.id == client_id).first()
            if not client:
                print(f"❌ Client '{client_id}' not found")
                return False

            # Check if source already exists
            existing = (
                db.query(DataSource)
                .filter(
                    DataSource.client_id == client_id,
                    DataSource.source_type == source_type,
                )
                .first()
            )
            if existing:
                print(f"⚠️  {source_type.upper()} source already exists for {client_id}")
                return False

            # Create config based on source type
            config = {}
            if source_type == "youtube":
                config = {"channel_id": external_id}
            elif source_type == "ga4":
                config = {"property_id": external_id}
            elif source_type == "attio":
                config = {}

            # Create data source
            source = DataSource(
                client_id=client_id,
                source_type=source_type,
                source_name=f"{client_id} {source_type.upper()}",
                external_id=external_id,
                is_enabled=True,
                config=config,
            )

            db.add(source)
            db.commit()

            print(
                f"✅ {source_type.upper()} source added for {client_id} (ID: {external_id})"
            )
            return True

    except Exception as e:
        print(f"❌ Error adding data source: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Add data sources to a client"
    )
    parser.add_argument("client_id", help="Client ID")
    parser.add_argument(
        "--source",
        choices=["youtube", "ga4", "attio"],
        help="Source type (if skipped, interactive mode)",
    )
    parser.add_argument("--external-id", help="External ID (channel_id, property_id, etc)")

    args = parser.parse_args()

    if args.source and args.external_id:
        # Direct mode
        add_data_source_to_db(args.client_id, args.source, args.external_id)
    else:
        # Interactive mode
        interactive_add(args.client_id)


if __name__ == "__main__":
    main()
