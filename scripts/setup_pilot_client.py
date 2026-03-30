#!/usr/bin/env python3
"""
Setup Heavy Duty Leads as the pilot client.

This script creates Heavy Duty Leads with all necessary data sources
and configuration to begin the multi-client system.

Usage:
    python scripts/setup_pilot_client.py --auto
    python scripts/setup_pilot_client.py --interactive
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client, DataSource
from datetime import datetime


def setup_heavy_duty_leads_auto():
    """Automatically setup Heavy Duty Leads with default configuration."""
    print("\n" + "=" * 70)
    print("  Setting Up Heavy Duty Leads - Pilot Client")
    print("=" * 70 + "\n")

    try:
        with get_db_session() as db:
            # Check if already exists
            existing = db.query(Client).filter(Client.id == "heavy-duty-leads").first()
            if existing:
                print("✅ Heavy Duty Leads already exists")
                print(f"   Client ID: {existing.id}")
                print(f"   Name: {existing.name}")
                print(f"   Industry: {existing.industry}")
                print(f"   Monthly Revenue: ${existing.monthly_revenue:,}")
                return True

            # Create Heavy Duty Leads client
            print("Creating Heavy Duty Leads client...")
            client = Client(
                id="heavy-duty-leads",
                name="Heavy Duty Leads",
                industry="Agency",
                monthly_revenue=100000,
                risk_tolerance="medium",
                strategic_goals=[
                    "Increase qualified leads",
                    "Lower CAC",
                    "Improve qualification rate",
                ],
                is_active=True,
                created_at=datetime.utcnow(),
            )
            db.add(client)
            db.commit()
            print("✅ Client created\n")

            # YouTube source (optional - add later with: --add-youtube flag)
            # Commenting out for now since you're not ready for YouTube yet
            # youtube_source = DataSource(
            #     client_id="heavy-duty-leads",
            #     source_type="youtube",
            #     source_name="Heavy Duty Leads YouTube",
            #     external_id="UCHeavyDutyLeads",
            #     is_enabled=True,
            #     config={"channel_id": "UCHeavyDutyLeads"},
            # )
            # db.add(youtube_source)
            # db.commit()
            print("⏭️  YouTube source (skipped - add later when ready)\n")

            # Add GA4 data source
            print("Adding GA4 data source...")
            ga4_source = DataSource(
                client_id="heavy-duty-leads",
                source_type="ga4",
                source_name="Heavy Duty Leads GA4",
                external_id="111111111",
                is_enabled=True,
                config={"property_id": "111111111"},
            )
            db.add(ga4_source)
            db.commit()
            print("✅ GA4 source added\n")

            # Add Attio data source
            print("Adding Attio CRM data source...")
            attio_source = DataSource(
                client_id="heavy-duty-leads",
                source_type="attio",
                source_name="Heavy Duty Leads Attio",
                external_id="heavy-duty-leads",
                is_enabled=True,
                config={},
            )
            db.add(attio_source)
            db.commit()
            print("✅ Attio source added\n")

            print("=" * 70)
            print("✅ Heavy Duty Leads Setup Complete!")
            print("=" * 70)
            print("\nClient Configuration:")
            print(f"  ID:               heavy-duty-leads")
            print(f"  Name:             Heavy Duty Leads")
            print(f"  Industry:         Agency")
            print(f"  Revenue:          $100,000/month")
            print(f"  Risk Tolerance:   Medium")
            print(f"  Strategic Goals:  3 (Increase leads, Lower CAC, Better qual)")
            print("\nData Sources:")
            print("  • GA4 (Property: 111111111)")
            print("  • Attio CRM")
            print("  • YouTube (⏭️ ready to add when you are)")
            print("\n" + "=" * 70)
            print("Next Steps:")
            print("=" * 70)
            print("\n1. Update credentials in .env file:")
            print("""
   # Heavy Duty Leads
   GOOGLE_CREDENTIALS_PATH=~/.config/reaper/hdl-service-account.json
   ATTIO_API_KEY=<your-attio-api-key>

   # YouTube credentials (add later when ready)
   # YOUTUBE_CLIENT_ID=<your-client-id>
   # YOUTUBE_CLIENT_SECRET=<your-client-secret>
""")
            print("\n2. Verify client was created:")
            print("   curl http://localhost:8000/api/clients")
            print("\n3. Start the system (3 terminals):")
            print("   Terminal 1: uvicorn reaper.main:app --reload")
            print("   Terminal 2: celery -A reaper.core.celery_app worker --loglevel=info")
            print("   Terminal 3: celery -A reaper.core.celery_app beat --loglevel=info")
            print("\n4. Trigger first sync:")
            print("   python scripts/sync_ga4.py --client-id heavy-duty-leads")
            print("   python scripts/sync_attio.py --client-id heavy-duty-leads")
            print("\n5. Add YouTube data source later (when ready):")
            print("   python scripts/add_data_source.py heavy-duty-leads \\")
            print("     --source youtube \\")
            print("     --external-id UCHeavyDutyLeads")
            print("\n" + "=" * 70)
            print("\n")

            return True

    except Exception as e:
        print(f"❌ Error setting up Heavy Duty Leads: {e}")
        return False


def setup_interactive():
    """Interactive setup (ask user for confirmation)."""
    print("\n" + "=" * 70)
    print("  Heavy Duty Leads Pilot Client Setup")
    print("=" * 70 + "\n")

    print("This will create Heavy Duty Leads with:")
    print("  • Client ID: heavy-duty-leads")
    print("  • Industry: Agency")
    print("  • Monthly Revenue: $100,000")
    print("  • Data Sources: YouTube, GA4, Attio CRM")
    print()

    confirm = input("Proceed with setup? (yes/no): ").strip().lower()
    if confirm in ("yes", "y"):
        return setup_heavy_duty_leads_auto()
    else:
        print("❌ Setup cancelled")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Setup Heavy Duty Leads pilot client")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Run setup automatically without confirmation",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run setup with confirmation prompts",
    )

    args = parser.parse_args()

    # Default to interactive if no flag
    if args.auto:
        success = setup_heavy_duty_leads_auto()
    elif args.interactive:
        success = setup_interactive()
    else:
        # Default: interactive
        success = setup_interactive()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
