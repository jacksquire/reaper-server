#!/usr/bin/env python3
"""Initialize a new client with data sources."""

import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client, DataSource


def main():
    parser = argparse.ArgumentParser(description="Initialize a new client")
    parser.add_argument("--id", required=True, help="Client ID (e.g., heavy_duty_leads)")
    parser.add_argument("--name", required=True, help="Client display name")
    parser.add_argument("--industry", default="", help="Industry")
    parser.add_argument("--website", default="", help="Website URL")
    parser.add_argument(
        "--risk-tolerance",
        choices=["low", "medium", "high"],
        default="medium",
        help="Risk tolerance level",
    )
    parser.add_argument("--youtube-channel", help="YouTube channel ID")
    parser.add_argument("--ga4-property", help="GA4 property ID")
    parser.add_argument("--attio-api-key", help="Attio API key")

    args = parser.parse_args()

    with get_db_session() as db:
        # Check if client exists
        existing = db.query(Client).filter(Client.id == args.id).first()
        if existing:
            print(f"Client {args.id} already exists!")
            return 1

        # Create client
        from reaper.models.client import RiskTolerance
        client = Client(
            id=args.id,
            name=args.name,
            industry=args.industry or None,
            website_url=args.website or None,
            risk_tolerance=RiskTolerance(args.risk_tolerance),
            strategic_goals=[],
            is_active=True,
        )
        db.add(client)

        # Add data sources
        from reaper.models.client import DataSourceType

        if args.youtube_channel:
            youtube_source = DataSource(
                client_id=args.id,
                source_type=DataSourceType.YOUTUBE,
                external_id=args.youtube_channel,
                sync_schedule="daily",
                is_enabled=True,
            )
            db.add(youtube_source)
            print(f"  Added YouTube data source: {args.youtube_channel}")

        if args.ga4_property:
            ga4_source = DataSource(
                client_id=args.id,
                source_type=DataSourceType.GA4,
                external_id=args.ga4_property,
                sync_schedule="daily",
                is_enabled=True,
            )
            db.add(ga4_source)
            print(f"  Added GA4 data source: {args.ga4_property}")

        if args.attio_api_key:
            attio_source = DataSource(
                client_id=args.id,
                source_type=DataSourceType.ATTIO,
                api_key=args.attio_api_key,
                sync_schedule="hourly",
                is_enabled=True,
            )
            db.add(attio_source)
            print(f"  Added Attio data source")

        db.commit()

        print(f"\n✓ Created client: {args.name} ({args.id})")
        print(f"  Industry: {args.industry or 'Not specified'}")
        print(f"  Risk Tolerance: {args.risk_tolerance}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
