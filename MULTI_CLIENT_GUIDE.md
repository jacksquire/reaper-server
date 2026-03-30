# The Reaper - Multi-Client/Brand Setup Guide

**Purpose:** Add new brands/clients to The Reaper system
**Architecture:** Client-isolated with shared infrastructure
**Status:** Ready for multi-client use

---

## 🏢 How Multi-Client Works

### Architecture Overview

```
Reaper Server (Shared Infrastructure)
├── Database (PostgreSQL)
│   ├── clients table (brand configurations)
│   ├── data_sources table (per-brand credentials)
│   ├── experiments table (client_id partitioned)
│   ├── observations table (client_id partitioned)
│   └── learnings table (client_id scoped memory)
│
├── Memory System (Qdrant)
│   ├── voice_dna vectors (scoped by client_id)
│   ├── experiment_results vectors (scoped by client_id)
│   └── learnings vectors (scoped by client_id)
│
├── API Endpoints
│   ├── /api/clients/{client_id}/...
│   └── /api/webhooks/... (handles all brands)
│
└── Task Queue (Celery)
    ├── sync_youtube_task(client_id)
    ├── sync_ga4_task(client_id)
    ├── run_marketing_strategist(client_id)
    └── run_reaper_synthesis(client_id)
```

### Key Concept: Client Isolation

Everything is keyed by `client_id`:
- Database queries filter by `client_id`
- Memory searches include `client_id` in context
- API endpoints accept `client_id` as parameter
- Tasks loop through all active clients
- No data leakage between brands

---

## 🚀 Quick Add: Create a New Client/Brand

### Method 1: Python Script (Recommended)

```python
# scripts/add_client.py
"""Add a new client to The Reaper system."""

import sys
from datetime import datetime
from sqlalchemy.orm import Session
from reaper.core.database import get_db_session
from reaper.models import Client


def add_client(
    client_id: str,
    name: str,
    industry: str,
    monthly_revenue: int,
    risk_tolerance: str = "medium",
    strategic_goals: list[str] | None = None,
):
    """Add a new client to the system."""

    with get_db_session() as db:
        # Check if client already exists
        existing = db.query(Client).filter(Client.id == client_id).first()
        if existing:
            print(f"❌ Client '{client_id}' already exists")
            return

        # Create new client
        client = Client(
            id=client_id,
            name=name,
            industry=industry,
            monthly_revenue=monthly_revenue,
            risk_tolerance=risk_tolerance,
            strategic_goals=strategic_goals or [],
            is_active=True,
            created_at=datetime.utcnow(),
        )

        db.add(client)
        db.commit()

        print(f"✅ Client '{name}' ({client_id}) created successfully")
        print(f"   Industry: {industry}")
        print(f"   Monthly Revenue: ${monthly_revenue:,}")
        print(f"   Risk Tolerance: {risk_tolerance}")
        print(f"   Strategic Goals: {len(strategic_goals or [])} goals")

        return client


if __name__ == "__main__":
    # Example: Add a new client
    add_client(
        client_id="acme-corp",
        name="ACME Corporation",
        industry="B2B SaaS",
        monthly_revenue=100000,
        risk_tolerance="high",
        strategic_goals=[
            "Increase qualified leads by 30%",
            "Improve demo-to-close rate",
            "Reduce customer acquisition cost",
        ],
    )
```

Run it:
```bash
python scripts/add_client.py
# Or with arguments:
python -c "
from scripts.add_client import add_client
add_client(
    client_id='your-brand',
    name='Your Brand Name',
    industry='Your Industry',
    monthly_revenue=50000,
)
"
```

### Method 2: Direct Database Insert

```bash
# Using psql directly
psql $DATABASE_URL << EOF
INSERT INTO clients (
    id, name, industry, monthly_revenue,
    risk_tolerance, strategic_goals, is_active, created_at
) VALUES (
    'your-brand-id',
    'Your Brand Name',
    'Industry',
    50000,
    'medium',
    '["Goal 1", "Goal 2", "Goal 3"]'::jsonb,
    true,
    NOW()
);
EOF
```

---

## 🔑 Add Data Sources for Each Brand

Each brand needs credentials for data sync. Add them per brand:

### YouTube Integration for a Brand

```python
# scripts/add_data_source.py
"""Add data source (YouTube, GA4, Attio) for a client."""

from sqlalchemy.orm import Session
from reaper.core.database import get_db_session
from reaper.models import DataSource


def add_youtube_source(
    client_id: str,
    channel_id: str,
    youtube_client_id: str | None = None,
    youtube_client_secret: str | None = None,
):
    """Add YouTube integration for a client."""

    with get_db_session() as db:
        source = DataSource(
            client_id=client_id,
            source_type="youtube",
            source_name=f"{client_id} YouTube",
            external_id=channel_id,
            is_enabled=True,
            config={
                "channel_id": channel_id,
                # Credentials stored in .env, not in DB
                # See setup instructions below
            },
        )

        db.add(source)
        db.commit()

        print(f"✅ YouTube source added for {client_id}")
        print(f"   Channel ID: {channel_id}")
        return source


def add_ga4_source(
    client_id: str,
    property_id: str,
):
    """Add GA4 integration for a client."""

    with get_db_session() as db:
        source = DataSource(
            client_id=client_id,
            source_type="ga4",
            source_name=f"{client_id} GA4",
            external_id=property_id,
            is_enabled=True,
            config={
                "property_id": property_id,
            },
        )

        db.add(source)
        db.commit()

        print(f"✅ GA4 source added for {client_id}")
        print(f"   Property ID: {property_id}")
        return source


def add_attio_source(client_id: str):
    """Add Attio CRM integration for a client."""

    with get_db_session() as db:
        source = DataSource(
            client_id=client_id,
            source_type="attio",
            source_name=f"{client_id} Attio",
            external_id=client_id,  # Using client_id as workspace identifier
            is_enabled=True,
            config={},
        )

        db.add(source)
        db.commit()

        print(f"✅ Attio source added for {client_id}")
        return source
```

Usage:
```python
# Add YouTube for new brand
add_youtube_source(
    client_id="acme-corp",
    channel_id="UCxxxxxxxx",
)

# Add GA4
add_ga4_source(
    client_id="acme-corp",
    property_id="123456789",
)

# Add Attio
add_attio_source(client_id="acme-corp")
```

---

## 🔐 Credential Management Per Client

### Option 1: Environment Variables (Single Workspace)

If all brands share the same YouTube/GA4 account:

```bash
# .env
YOUTUBE_CLIENT_ID=shared-client-id
YOUTUBE_CLIENT_SECRET=shared-secret
GOOGLE_CREDENTIALS_PATH=~/.config/reaper/google-service-account.json
ATTIO_API_KEY=shared-api-key
```

### Option 2: Per-Client Credentials (Multiple Workspaces)

If each brand has its own accounts:

```bash
# .env
# Brand 1: Heavy Duty Leads
HDL_YOUTUBE_CLIENT_ID=hdl-youtube-id
HDL_YOUTUBE_CLIENT_SECRET=hdl-youtube-secret
HDL_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/hdl-service-account.json
HDL_ATTIO_API_KEY=hdl-attio-key

# Brand 2: ACME Corp
ACME_YOUTUBE_CLIENT_ID=acme-youtube-id
ACME_YOUTUBE_CLIENT_SECRET=acme-youtube-secret
ACME_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/acme-service-account.json
ACME_ATTIO_API_KEY=acme-attio-key
```

Then update the agent to use per-client credentials:

```python
# reaper/core/config.py
def get_credentials_for_client(client_id: str) -> dict:
    """Get API credentials for a specific client."""

    prefix = client_id.upper().replace("-", "_")

    return {
        "youtube_client_id": os.getenv(f"{prefix}_YOUTUBE_CLIENT_ID"),
        "youtube_client_secret": os.getenv(f"{prefix}_YOUTUBE_CLIENT_SECRET"),
        "google_credentials_path": os.getenv(f"{prefix}_GOOGLE_CREDENTIALS_PATH"),
        "attio_api_key": os.getenv(f"{prefix}_ATTIO_API_KEY"),
    }
```

### Option 3: Database-Encrypted Credentials

For production, store encrypted credentials in database:

```python
from cryptography.fernet import Fernet

class DataSourceCredential(Base):
    """Encrypted credentials storage."""
    __tablename__ = "data_source_credentials"

    id = Column(Integer, primary_key=True)
    data_source_id = Column(Integer, ForeignKey("data_sources.id"))
    credential_name = Column(String)  # "youtube_client_id", etc
    encrypted_value = Column(String)  # Fernet encrypted

    @staticmethod
    def encrypt(value: str, key: str) -> str:
        f = Fernet(key.encode())
        return f.encrypt(value.encode()).decode()

    @staticmethod
    def decrypt(encrypted_value: str, key: str) -> str:
        f = Fernet(key.encode())
        return f.decrypt(encrypted_value.encode()).decode()
```

---

## 📅 Daily Cycle Per Client

The scheduler automatically loops through all active clients:

```python
# reaper/core/celery_app.py

app.conf.beat_schedule = {
    'sync-all-youtube': {
        'task': 'reaper.workers.sync_worker.sync_all_youtube',
        'schedule': crontab(hour=13, minute=0),  # 5am PST
    },
}

# In sync_worker.py
@shared_task
def sync_all_youtube():
    """Sync YouTube for all active clients."""
    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

        results = []
        for client in clients:
            result = sync_youtube_task.delay(client.id)
            results.append({
                'client_id': client.id,
                'task_id': result.id,
            })

        return {
            'clients_queued': len(results),
            'results': results,
        }
```

So the daily cycle automatically scales:
- 1 brand → 1 sync + 1 strategist + 1 reaper
- 3 brands → 3 syncs + 3 strategists + 3 reaper decisions
- 10 brands → 10x of each (parallel execution)

---

## 🎯 Example: Add 3 Brands

### Step 1: Create Clients

```python
from scripts.add_client import add_client

# Brand 1: Heavy Duty Leads (already exists)
# (skip if already created)

# Brand 2: ACME Corporation
add_client(
    client_id="acme-corp",
    name="ACME Corporation",
    industry="B2B SaaS",
    monthly_revenue=100000,
    risk_tolerance="high",
    strategic_goals=[
        "Increase qualified leads by 30%",
        "Improve demo-to-close rate",
        "Reduce customer acquisition cost",
    ],
)

# Brand 3: Tech Startup Inc
add_client(
    client_id="tech-startup",
    name="Tech Startup Inc",
    industry="Venture-Backed Startup",
    monthly_revenue=75000,
    risk_tolerance="very_high",
    strategic_goals=[
        "Achieve product-market fit",
        "Scale to 10K MRR",
        "Build brand authority",
    ],
)
```

### Step 2: Add Data Sources

```python
from scripts.add_data_source import add_youtube_source, add_ga4_source, add_attio_source

# ACME Corp
add_youtube_source("acme-corp", "UCacmecorp")
add_ga4_source("acme-corp", "123456789")
add_attio_source("acme-corp")

# Tech Startup
add_youtube_source("tech-startup", "UCtechstartup")
add_ga4_source("tech-startup", "987654321")
add_attio_source("tech-startup")
```

### Step 3: Add Credentials to .env

```bash
# ACME Corp
ACME_YOUTUBE_CLIENT_ID=acme-youtube-id
ACME_YOUTUBE_CLIENT_SECRET=acme-youtube-secret
ACME_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/acme-service-account.json
ACME_ATTIO_API_KEY=acme-attio-api-key

# Tech Startup
TECHSTARTUP_YOUTUBE_CLIENT_ID=techstartup-youtube-id
TECHSTARTUP_YOUTUBE_CLIENT_SECRET=techstartup-youtube-secret
TECHSTARTUP_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/techstartup-service-account.json
TECHSTARTUP_ATTIO_API_KEY=techstartup-attio-api-key
```

### Step 4: Verify Setup

```bash
# Check clients
curl http://localhost:8000/api/clients | jq

# Output:
# [
#   {
#     "id": "heavy-duty-leads",
#     "name": "Heavy Duty Leads",
#     "industry": "Agency",
#     ...
#   },
#   {
#     "id": "acme-corp",
#     "name": "ACME Corporation",
#     "industry": "B2B SaaS",
#     ...
#   },
#   {
#     "id": "tech-startup",
#     "name": "Tech Startup Inc",
#     "industry": "Venture-Backed Startup",
#     ...
#   }
# ]
```

### Step 5: Monitor Per-Client

```bash
# Get decisions for ACME
curl http://localhost:8000/api/clients/acme-corp/decisions | jq

# Get experiments for Tech Startup
curl http://localhost:8000/api/clients/tech-startup/experiments | jq

# Get metrics for Heavy Duty Leads
curl "http://localhost:8000/api/clients/heavy-duty-leads/metrics/daily?start_date=2026-03-01&end_date=2026-03-26" | jq
```

---

## 🧠 Memory System: Per-Client Learning

Each brand maintains separate learnings:

```python
# Stored in Qdrant with client_id context
memory.add_experiment_result(
    client_id="acme-corp",  # ← Scoped to this client
    hypothesis="Adding social proof to pricing page",
    result="significant_win",
    lift=12.5,
    confidence=0.98,
    tags=["social-proof", "pricing"],
)

# When Reaper scores hypotheses for ACME, it queries:
similar_experiments = memory.search_experiment_results(
    client_id="acme-corp",  # ← Only ACME's history
    query="trust signals on pricing page",
    limit=5,
)

# Returns only ACME's precedents, not Heavy Duty Leads' or Tech Startup's
```

---

## 📊 Monitoring Multiple Brands

### Dashboard Queries

```bash
# List all active brands
curl http://localhost:8000/api/clients | jq '.[] | {id, name, is_active}'

# Get pending decisions across all brands
psql $DATABASE_URL << EOF
SELECT
    client_id,
    hypothesis,
    created_at
FROM daily_decisions
WHERE status = 'pending'
ORDER BY created_at DESC;
EOF

# Count experiments per brand
psql $DATABASE_URL << EOF
SELECT
    client_id,
    status,
    COUNT(*) as count
FROM experiments
GROUP BY client_id, status;
EOF

# View recent learnings per brand
psql $DATABASE_URL << EOF
SELECT
    client_id,
    type,
    created_at,
    metadata
FROM learnings
WHERE created_at > NOW() - INTERVAL '7 days'
ORDER BY client_id, created_at DESC;
EOF
```

### Celery Monitoring

```bash
# View active tasks
celery -A reaper.core.celery_app inspect active

# View completed tasks per client
celery -A reaper.core.celery_app inspect registered | jq

# View queued tasks
celery -A reaper.core.celery_app inspect active_queues
```

---

## 🔄 Scaling Across Brands

### Load Distribution

With Celery, tasks scale automatically:

```
Celery Beat (Scheduler)
    ↓
    └── sync_all_youtube()
        ├── sync_youtube_task("heavy-duty-leads")
        ├── sync_youtube_task("acme-corp")
        └── sync_youtube_task("tech-startup")

    └── run_marketing_strategist()
        ├── run_marketing_strategist("heavy-duty-leads")
        ├── run_marketing_strategist("acme-corp")
        └── run_marketing_strategist("tech-startup")
```

Each client task can run in parallel (with `concurrency=4` or higher).

### Performance Notes

- **1-3 brands:** Single Celery worker sufficient
- **4-10 brands:** Increase `concurrency=8` or more
- **10+ brands:** Consider multiple Celery workers
- **API:** No scaling needed (FastAPI handles all clients)
- **Database:** Partition by `client_id` for query performance

---

## 🧪 Testing with Multiple Brands

### Local Setup with Test Data

```python
# tests/conftest.py - Add more test clients

@pytest.fixture
def test_clients(db_session):
    """Create multiple test clients."""
    clients = [
        Client(
            id="test-client-1",
            name="Test Client 1",
            industry="Tech",
            monthly_revenue=50000,
        ),
        Client(
            id="test-client-2",
            name="Test Client 2",
            industry="SaaS",
            monthly_revenue=100000,
        ),
        Client(
            id="test-client-3",
            name="Test Client 3",
            industry="B2B",
            monthly_revenue=75000,
        ),
    ]
    db_session.add_all(clients)
    db_session.commit()
    return clients
```

### Test Multi-Client Sync

```python
def test_sync_all_brands(test_clients, db_session):
    """Test that sync works for all brands."""
    from reaper.workers.sync_worker import sync_all_youtube

    result = sync_all_youtube()

    # Should have queued 3 tasks
    assert result['clients_queued'] == 3
    assert len(result['results']) == 3
```

---

## 🚀 Deploying Multi-Client to Production

### Railway Configuration

Each brand needs separate environment variables:

```yaml
# railway.toml or Railway UI

# Brand 1
HDL_YOUTUBE_CLIENT_ID=${HDL_YOUTUBE_CLIENT_ID}
HDL_YOUTUBE_CLIENT_SECRET=${HDL_YOUTUBE_CLIENT_SECRET}

# Brand 2
ACME_YOUTUBE_CLIENT_ID=${ACME_YOUTUBE_CLIENT_ID}
ACME_YOUTUBE_CLIENT_SECRET=${ACME_YOUTUBE_CLIENT_SECRET}

# ... etc
```

### Database Schema in Production

```sql
-- Production: Ensure client_id partitioning
CREATE INDEX idx_experiments_client_status
  ON experiments(client_id, status);

CREATE INDEX idx_observations_client_date
  ON observations(client_id, observation_date);

CREATE INDEX idx_daily_decisions_client_status
  ON daily_decisions(client_id, status);

-- For fast client listing
CREATE INDEX idx_clients_is_active
  ON clients(is_active);
```

---

## 📈 Scaling Pattern: From 1 → 100 Brands

### Phase 1: Single Brand (Current)
- 1 Heavy Duty Leads
- Test locally
- Verify all systems

### Phase 2: 3-5 Brands
- Add 2-4 more brands locally
- Test multi-client daily cycle
- Verify no data leakage

### Phase 3: Deploy Multi-Client MVP
- Deploy to Railway with 3-5 brands
- Monitor each brand separately
- Adjust Celery concurrency as needed

### Phase 4: Scale to 10+ Brands
- Add more Celery workers if needed
- Implement monitoring dashboard
- Set up per-brand alerting

### Phase 5: Enterprise (50-100 brands)
- Dedicated database per brand (optional)
- Separate Celery workers per tier
- Advanced monitoring and analytics
- Custom per-brand feature flags

---

## ✅ Checklist: Add a New Brand

- [ ] Create client entry in database
  ```bash
  python scripts/add_client.py
  ```

- [ ] Add data sources (YouTube, GA4, Attio)
  ```bash
  python scripts/add_data_source.py
  ```

- [ ] Add API credentials to .env
  ```bash
  # Edit .env with brand's API keys
  ```

- [ ] Verify client appears in API
  ```bash
  curl http://localhost:8000/api/clients | jq
  ```

- [ ] Test per-client endpoints
  ```bash
  curl http://localhost:8000/api/clients/{client_id}/decisions
  ```

- [ ] Wait for next scheduled cycle
  ```bash
  # Or manually trigger for testing
  celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_marketing_strategist --args '["new-brand"]'
  ```

- [ ] Monitor decisions and experiments
  ```bash
  curl http://localhost:8000/api/clients/{client_id}/decisions
  ```

---

## 🎯 Quick Reference: Brand vs System

| Component | Per-Brand | Shared |
|-----------|-----------|--------|
| Client record | ✅ | - |
| Data sources | ✅ | - |
| API credentials | ✅ | - |
| Database partition key | `client_id` | - |
| Memory/learnings | ✅ | - |
| Daily sync tasks | ✅ | - |
| Agents | - | ✅ (run per brand) |
| API server | - | ✅ |
| Celery worker | - | ✅ (but tasks scoped) |
| FastAPI routes | - | ✅ (parameterized by client_id) |

---

## 📞 Support

**For each new brand:**
1. Use `scripts/add_client.py` to create entry
2. Use `scripts/add_data_source.py` to add integrations
3. Add API keys to `.env` (environment-scoped or database-encrypted)
4. Verify via `curl http://localhost:8000/api/clients`
5. Monitor via client-specific API endpoints

**Architecture ensures:**
- No data leakage between brands
- Independent decision-making per brand
- Scalable from 1 → 100+ brands
- Same infrastructure, different data

---

**Multi-Client Ready:** ✅
**Max Brands (Local):** 10-20 (depends on hardware)
**Max Brands (Production):** 100+ (with proper scaling)

Start with 1-2 test brands locally, then scale!
