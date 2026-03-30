#!/bin/bash
# Setup script for Heavy Duty Leads - first pilot client

set -e

echo "============================================"
echo "Heavy Duty Leads - Onboarding"
echo "============================================"
echo ""
echo "This script initializes Heavy Duty Leads as"
echo "the first pilot client for The Reaper."
echo ""

# Check if database is ready
echo "1️⃣  Checking database connection..."
python scripts/test_db.py >/dev/null 2>&1 || {
    echo "✗ Database not available. Run ./setup_dev.sh first"
    exit 1
}
echo "✓ Database ready"

# Create client
echo ""
echo "2️⃣  Creating Heavy Duty Leads client..."
python scripts/init_client.py \
    --id heavy_duty_leads \
    --name "Heavy Duty Leads" \
    --industry "Lead Generation" \
    --website "https://heavydutyleads.com" \
    --risk-tolerance medium

echo ""
echo "3️⃣  Setting strategic goals..."

# Create Python script to set strategic goals
python3 << 'EOF'
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client

with get_db_session() as db:
    client = db.query(Client).filter(Client.id == "heavy_duty_leads").first()
    if client:
        client.strategic_goals = [
            {
                "goal": "Increase demo bookings by 20% in Q1 2026",
                "metric": "demos_booked",
                "current": 120,
                "target": 144,
                "priority": 1
            },
            {
                "goal": "Reduce customer acquisition cost by 15%",
                "metric": "cac",
                "current": 250,
                "target": 212.50,
                "priority": 2
            },
            {
                "goal": "Improve conversion rate from inquiry to qualified lead",
                "metric": "qualification_rate",
                "current": 0.35,
                "target": 0.45,
                "priority": 3
            }
        ]
        client.monthly_revenue = 50000
        client.primary_contact_name = "Jack Squire"
        client.primary_contact_email = "jack@outriderdigital.com"
        client.target_audience = "B2B service businesses looking for qualified leads (plumbing, HVAC, electrical)"
        db.commit()
        print("✓ Strategic goals set")

EOF

echo ""
echo "4️⃣  Configuring data sources..."

# Add more detailed output
python3 << 'EOF'
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import get_db_session
from reaper.models import Client, DataSource
from reaper.models.client import DataSourceType

with get_db_session() as db:
    client = db.query(Client).filter(Client.id == "heavy_duty_leads").first()
    if client:
        sources = db.query(DataSource).filter(DataSource.client_id == "heavy_duty_leads").all()

        print(f"  Configured {len(sources)} data source(s):")
        for source in sources:
            print(f"    - {source.source_type.value}: {source.external_id or source.external_name or 'Ready to configure'}")

        print()
        print("  Next steps to complete data source setup:")
        print()
        print("  1. YouTube Integration:")
        print("     python scripts/init_client.py \\")
        print("       --id heavy_duty_leads --youtube-channel 'UC...' --update")
        print()
        print("  2. GA4 Integration:")
        print("     Add to .env: GA4 service account credentials")
        print("     python scripts/init_client.py \\")
        print("       --id heavy_duty_leads --ga4-property '123456789' --update")
        print()
        print("  3. Attio CRM Integration:")
        print("     Add to .env: ATTIO_API_KEY=...")
        print("     python scripts/init_client.py \\")
        print("       --id heavy_duty_leads --attio-api-key 'key_...' --update")

EOF

echo ""
echo "============================================"
echo "✅ Heavy Duty Leads Onboarded!"
echo "============================================"
echo ""
echo "Client Details:"
echo "  ID: heavy_duty_leads"
echo "  Name: Heavy Duty Leads"
echo "  Industry: Lead Generation"
echo "  Website: https://heavydutyleads.com"
echo "  Risk Tolerance: medium"
echo ""
echo "Next Steps:"
echo ""
echo "1. Complete data source configuration (see above)"
echo ""
echo "2. Start the system:"
echo "   Terminal 1: uvicorn reaper.main:app --reload"
echo "   Terminal 2: celery -A reaper.core.celery_app worker --loglevel=info"
echo "   Terminal 3: celery -A reaper.core.celery_app beat --loglevel=info"
echo ""
echo "3. Check API dashboard:"
echo "   http://localhost:8000/docs"
echo ""
echo "4. List client:"
echo "   curl http://localhost:8000/api/clients/heavy_duty_leads"
echo ""
