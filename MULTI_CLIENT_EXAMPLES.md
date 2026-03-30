# The Reaper - Multi-Client Examples

**Quick start:** Add brands and manage them independently

---

## 🚀 Example 1: Add 3 Brands Quickly

### Terminal 1: Add Heavy Duty Leads (if not exists)
```bash
python scripts/add_client.py \
  --client-id heavy-duty-leads \
  --name "Heavy Duty Leads" \
  --industry "Agency" \
  --revenue 100000 \
  --goals "['Increase qualified leads','Lower CAC','Improve qualification rate']"
```

### Terminal 2: Add ACME Corp
```bash
python scripts/add_client.py \
  --client-id acme-corp \
  --name "ACME Corporation" \
  --industry "B2B SaaS" \
  --revenue 100000 \
  --risk "high" \
  --goals "['Increase demo bookings','Improve sales efficiency','Build brand authority']"
```

### Terminal 3: Add Tech Startup
```bash
python scripts/add_client.py \
  --client-id tech-startup \
  --name "Tech Startup Inc" \
  --industry "Venture-Backed" \
  --revenue 75000 \
  --risk "very_high" \
  --goals "['Achieve product-market fit','Scale to 10K MRR','Build early adopter community']"
```

### Verify All Clients Created
```bash
curl http://localhost:8000/api/clients | jq '.[] | {id, name, industry, monthly_revenue}'
```

Expected output:
```json
{
  "id": "heavy-duty-leads",
  "name": "Heavy Duty Leads",
  "industry": "Agency",
  "monthly_revenue": 100000
}
{
  "id": "acme-corp",
  "name": "ACME Corporation",
  "industry": "B2B SaaS",
  "monthly_revenue": 100000
}
{
  "id": "tech-startup",
  "name": "Tech Startup Inc",
  "industry": "Venture-Backed",
  "monthly_revenue": 75000
}
```

---

## 📊 Example 2: Add Data Sources

### Add YouTube for All Brands
```bash
# Heavy Duty Leads
python scripts/add_data_source.py heavy-duty-leads \
  --source youtube \
  --external-id "UCHeavyDutyLeads"

# ACME Corp
python scripts/add_data_source.py acme-corp \
  --source youtube \
  --external-id "UCACMECorp"

# Tech Startup
python scripts/add_data_source.py tech-startup \
  --source youtube \
  --external-id "UCTechStartup"
```

### Add GA4 for All Brands
```bash
# Heavy Duty Leads
python scripts/add_data_source.py heavy-duty-leads \
  --source ga4 \
  --external-id "111111111"

# ACME Corp
python scripts/add_data_source.py acme-corp \
  --source ga4 \
  --external-id "222222222"

# Tech Startup
python scripts/add_data_source.py tech-startup \
  --source ga4 \
  --external-id "333333333"
```

### Add Attio for All Brands
```bash
python scripts/add_data_source.py heavy-duty-leads --source attio
python scripts/add_data_source.py acme-corp --source attio
python scripts/add_data_source.py tech-startup --source attio
```

### Verify Data Sources
```bash
psql $DATABASE_URL << EOF
SELECT client_id, source_type, external_id, is_enabled
FROM data_sources
ORDER BY client_id;
EOF
```

---

## 🔑 Example 3: Add Credentials to .env

Edit your `.env` file:

```bash
# Heavy Duty Leads (shared credentials)
YOUTUBE_CLIENT_ID=hdl-youtube-client-id
YOUTUBE_CLIENT_SECRET=hdl-youtube-client-secret
GOOGLE_CREDENTIALS_PATH=~/.config/reaper/hdl-service-account.json
ATTIO_API_KEY=hdl-attio-api-key

# Alternative: Per-client credentials (keep separate if each brand has its own)
# ACME Corp
ACMECORP_YOUTUBE_CLIENT_ID=acme-youtube-client-id
ACMECORP_YOUTUBE_CLIENT_SECRET=acme-youtube-client-secret
ACMECORP_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/acme-service-account.json
ACMECORP_ATTIO_API_KEY=acme-attio-api-key

# Tech Startup
TECHSTARTUP_YOUTUBE_CLIENT_ID=tech-youtube-client-id
TECHSTARTUP_YOUTUBE_CLIENT_SECRET=tech-youtube-client-secret
TECHSTARTUP_GOOGLE_CREDENTIALS_PATH=~/.config/reaper/tech-service-account.json
TECHSTARTUP_ATTIO_API_KEY=tech-attio-api-key
```

---

## 📅 Example 4: See Daily Cycle for Each Brand

Once the server is running with Celery:

### Check Heavy Duty Leads Sync
```bash
# See last sync for this brand
psql $DATABASE_URL << EOF
SELECT client_id, source_type, last_synced_at, error_message
FROM data_sources
WHERE client_id = 'heavy-duty-leads'
ORDER BY last_synced_at DESC;
EOF
```

### Check ACME Corp's Pending Decision
```bash
curl http://localhost:8000/api/clients/acme-corp/decisions | jq '.[] | select(.status=="pending")'
```

### Check Tech Startup's Experiments
```bash
curl http://localhost:8000/api/clients/tech-startup/experiments | jq '.[] | {id, hypothesis, status}'
```

---

## 🎯 Example 5: Trigger Manual Sync Per Brand

Instead of waiting for the scheduler, trigger manually for testing:

```bash
# Trigger YouTube sync for Heavy Duty Leads
celery -A reaper.core.celery_app call reaper.workers.sync_worker.sync_youtube_task --args '["heavy-duty-leads"]'

# Trigger GA4 sync for ACME Corp
celery -A reaper.core.celery_app call reaper.workers.sync_worker.sync_ga4_task --args '["acme-corp"]'

# Trigger Strategist analysis for Tech Startup
celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_marketing_strategist --args '["tech-startup"]'

# Trigger Reaper synthesis for all brands
celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_reaper_synthesis
```

---

## 📈 Example 6: Monitor All Brands Simultaneously

### Dashboard: Pending Decisions Across All Brands
```bash
psql $DATABASE_URL << EOF
SELECT
  client_id,
  hypothesis,
  priority_score,
  created_at
FROM daily_decisions
WHERE status = 'pending'
ORDER BY priority_score DESC, created_at DESC;
EOF
```

Output example:
```
         client_id         |            hypothesis            | priority_score |         created_at
---------------------------+----------------------------------+----------------+----------------------------
 acme-corp                 | Add social proof to pricing page | 85             | 2026-03-26 14:32:45
 heavy-duty-leads          | Update CTA button color          | 78             | 2026-03-26 14:31:22
 tech-startup              | Simplify lead form               | 72             | 2026-03-26 14:30:00
```

### Dashboard: Active Experiments Per Brand
```bash
psql $DATABASE_URL << EOF
SELECT
  client_id,
  COUNT(*) as experiment_count,
  SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running
FROM experiments
GROUP BY client_id
ORDER BY running DESC;
EOF
```

Output example:
```
     client_id     | experiment_count | running
-------------------+------------------+---------
 heavy-duty-leads  | 12               | 2
 acme-corp         | 8                | 1
 tech-startup      | 3                | 0
```

### Dashboard: Learning Accumulation
```bash
psql $DATABASE_URL << EOF
SELECT
  client_id,
  type,
  COUNT(*) as count
FROM learnings
WHERE created_at > NOW() - INTERVAL '30 days'
GROUP BY client_id, type
ORDER BY client_id, count DESC;
EOF
```

Output example:
```
     client_id     |        type         | count
-------------------+---------------------+-------
 acme-corp         | experiment_result   | 12
 acme-corp         | voice_dna           | 1
 heavy-duty-leads  | experiment_result   | 8
 heavy-duty-leads  | voice_dna           | 1
 tech-startup      | experiment_result   | 3
```

---

## 🧪 Example 7: Test with Mock Data (Local)

### Setup Test Data for All 3 Brands
```python
# test_multi_client.py
import pytest
from sqlalchemy.orm import Session
from reaper.models import Client, DataSource, Observation
from reaper.core.database import get_db_session
from datetime import datetime, timedelta


def test_multi_client_isolation():
    """Verify no data leakage between brands."""
    with get_db_session() as db:
        # Add observations for different brands
        today = datetime.utcnow().date()

        # Heavy Duty Leads observations
        for i in range(5):
            obs = Observation(
                client_id="heavy-duty-leads",
                observation_date=today - timedelta(days=i),
                metric_name="sessions",
                metric_value=1000 + i * 50,
            )
            db.add(obs)

        # ACME Corp observations
        for i in range(5):
            obs = Observation(
                client_id="acme-corp",
                observation_date=today - timedelta(days=i),
                metric_name="sessions",
                metric_value=2000 + i * 100,
            )
            db.add(obs)

        # Tech Startup observations
        for i in range(5):
            obs = Observation(
                client_id="tech-startup",
                observation_date=today - timedelta(days=i),
                metric_name="sessions",
                metric_value=500 + i * 25,
            )
            db.add(obs)

        db.commit()

        # Verify isolation: Query for each brand returns only their data
        hdl_obs = db.query(Observation).filter(
            Observation.client_id == "heavy-duty-leads"
        ).count()
        assert hdl_obs == 5, "Should have 5 HDL observations"

        acme_obs = db.query(Observation).filter(
            Observation.client_id == "acme-corp"
        ).count()
        assert acme_obs == 5, "Should have 5 ACME observations"

        tech_obs = db.query(Observation).filter(
            Observation.client_id == "tech-startup"
        ).count()
        assert tech_obs == 5, "Should have 5 Tech Startup observations"

        # Cross-brand query still works (for dashboards)
        total = db.query(Observation).count()
        assert total == 15, "Total should be 15"

        print("✅ Multi-client isolation verified")


if __name__ == "__main__":
    test_multi_client_isolation()
```

Run it:
```bash
python test_multi_client.py
```

---

## 🚀 Example 8: Deploy Multi-Client to Railway

### Step 1: Create Railway Project
```bash
railway init
railway add --database postgres
railway add --database redis
```

### Step 2: Add All Brands' Environment Variables
```bash
# In Railway UI → Variables, add:

# Heavy Duty Leads
YOUTUBE_CLIENT_ID=hdl-...
YOUTUBE_CLIENT_SECRET=hdl-...
ATTIO_API_KEY=hdl-...

# ACME Corp
ACMECORP_YOUTUBE_CLIENT_ID=acme-...
ACMECORP_YOUTUBE_CLIENT_SECRET=acme-...
ACMECORP_ATTIO_API_KEY=acme-...

# Tech Startup
TECHSTARTUP_YOUTUBE_CLIENT_ID=tech-...
TECHSTARTUP_YOUTUBE_CLIENT_SECRET=tech-...
TECHSTARTUP_ATTIO_API_KEY=tech-...

# Database and Redis (auto-set)
DATABASE_URL=...
REDIS_URL=...
```

### Step 3: Deploy
```bash
railway up
```

### Step 4: Create Clients in Production Database
```bash
# Via Railway remote connection
railway run python scripts/add_client.py \
  --client-id acme-corp \
  --name "ACME Corporation" \
  --industry "B2B SaaS" \
  --revenue 100000
```

### Step 5: Monitor All Brands
```bash
# View live logs for all brands
railway logs

# Or check specific brand status
curl https://reaper-<app>.railway.app/api/clients/acme-corp/decisions

# Or check all brands
curl https://reaper-<app>.railway.app/api/clients | jq
```

---

## 📊 Example 9: Scale from 3 → 10 Brands

Just repeat the pattern for each new brand:

```bash
#!/bin/bash
# add_multiple_brands.sh

brands=(
  "client4:Client Four:Tech:60000"
  "client5:Client Five:Finance:150000"
  "client6:Client Six:Retail:80000"
  "client7:Client Seven:Health:90000"
  "client8:Client Eight:Legal:70000"
)

for brand in "${brands[@]}"; do
  IFS=':' read -r id name industry revenue <<< "$brand"

  echo "Adding $name..."
  python scripts/add_client.py \
    --client-id "$id" \
    --name "$name" \
    --industry "$industry" \
    --revenue "$revenue"

  # Add data sources
  python scripts/add_data_source.py "$id" --source youtube --external-id "UC$id"
  python scripts/add_data_source.py "$id" --source ga4 --external-id "123456789"
  python scripts/add_data_source.py "$id" --source attio
done

echo "✅ All brands added!"
```

Run it:
```bash
bash add_multiple_brands.sh
```

---

## ✅ Verification: Multi-Client Setup Complete

```bash
# 1. Count brands
curl http://localhost:8000/api/clients | jq 'length'
# Should output: 3 (or more)

# 2. Verify each brand has data sources
psql $DATABASE_URL << EOF
SELECT client_id, COUNT(*) as sources
FROM data_sources
GROUP BY client_id;
EOF

# 3. Check Celery is working for all brands
celery -A reaper.core.celery_app inspect active

# 4. Verify in API
for brand in heavy-duty-leads acme-corp tech-startup; do
  echo "=== $brand ==="
  curl -s "http://localhost:8000/api/clients/$brand/decisions" | jq 'length'
done

echo "✅ Multi-client setup verified!"
```

---

## 🎯 Next: Managing Multiple Brands

Once you have 3+ brands running:

1. **Monitor independently**
   - Each brand has its own API endpoints
   - Each brand accumulates its own learnings
   - Each brand gets independent daily decisions

2. **Scale the workers**
   - If 1-3 brands: 1 Celery worker is fine
   - If 4-10 brands: Increase concurrency to 8
   - If 10+ brands: Consider multiple workers

3. **Add more data sources**
   - DataForSEO for keyword rankings
   - Google Search Console for search data
   - SE Ranking for competitor tracking

4. **Build a multi-brand dashboard**
   - Show all pending decisions
   - Show active experiments across brands
   - Show learning accumulation per brand

---

**Multi-Client Ready:** ✅
**Scalable:** From 1 → 100+ brands
**Isolated:** No data leakage between brands
**Simple:** Just run scripts to add new brands

Start with 3 test brands and validate the system works at scale!
