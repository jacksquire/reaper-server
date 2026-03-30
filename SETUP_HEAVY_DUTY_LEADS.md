# Setting Up Heavy Duty Leads - Pilot Client

**Quick Start:** Get Heavy Duty Leads configured in the Reaper system with GA4 and Attio CRM (YouTube ready for later).

---

## Phase 1: Create the Client (5 minutes)

Run the automated setup script:

```bash
python scripts/setup_pilot_client.py --auto
```

**What this does:**
- ✅ Creates the `heavy-duty-leads` client in the database
- ✅ Adds GA4 data source (ready for your credentials)
- ✅ Adds Attio CRM data source (ready for your API key)
- ⏭️ Skips YouTube (you can add this later)

**Output:**
```
========================================================================
  Setting Up Heavy Duty Leads - Pilot Client
========================================================================

Creating Heavy Duty Leads client...
✅ Client created

Adding GA4 data source...
✅ GA4 source added

Adding Attio CRM data source...
✅ Attio source added

⏭️  YouTube source (skipped - add later when ready)

========================================================================
✅ Heavy Duty Leads Setup Complete!
========================================================================

Client Configuration:
  ID:               heavy-duty-leads
  Name:             Heavy Duty Leads
  Industry:         Agency
  Revenue:          $100,000/month
  Risk Tolerance:   Medium
  Strategic Goals:  3 (Increase leads, Lower CAC, Better qual)

Data Sources:
  • GA4 (Property: 111111111)
  • Attio CRM
  • YouTube (⏭️ ready to add when you are)
```

**Verify:**
```bash
# Check the client was created
curl http://localhost:8000/api/clients | jq '.[] | select(.id == "heavy-duty-leads")'

# Check data sources
psql $DATABASE_URL << EOF
SELECT client_id, source_type, external_id, is_enabled
FROM data_sources
WHERE client_id = 'heavy-duty-leads'
ORDER BY source_type;
EOF
```

---

## Phase 2: Add Your GA4 Credentials

### Get Your Google Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new service account:
   - Click "Service Accounts" in the left menu
   - Click "Create Service Account"
   - Name it: `reaper-ga4`
   - Grant roles:
     - Viewer (for Google Analytics 4)
3. Create a JSON key:
   - Click the service account you just created
   - Go to "Keys" tab
   - Add Key → JSON
   - This downloads a JSON file

### Store the Credentials

```bash
# Create the credential directory
mkdir -p ~/.config/reaper

# Copy your Google service account JSON
cp ~/Downloads/reaper-ga4-service-account.json ~/.config/reaper/hdl-service-account.json

# Update .env
echo "GOOGLE_CREDENTIALS_PATH=$HOME/.config/reaper/hdl-service-account.json" >> .env
```

### Update Data Source with Actual GA4 Property ID

Get your GA4 Property ID from Google Analytics:
1. Go to [Google Analytics](https://analytics.google.com/)
2. Select Heavy Duty Leads' property
3. Go to Admin → Property Settings
4. Copy the Property ID (looks like `123456789`)

Update the data source:
```bash
psql $DATABASE_URL << EOF
UPDATE data_sources
SET external_id = '123456789',
    config = '{"property_id": "123456789"}'
WHERE client_id = 'heavy-duty-leads'
AND source_type = 'ga4';
EOF
```

**Verify:**
```bash
psql $DATABASE_URL << EOF
SELECT external_id, config
FROM data_sources
WHERE client_id = 'heavy-duty-leads' AND source_type = 'ga4';
EOF
```

---

## Phase 3: Add Your Attio API Key

### Get Your Attio API Key

1. Go to your [Attio workspace](https://app.attio.com/)
2. Go to Settings → API → API Keys
3. Create a new API key (or copy existing)
4. Give it a name like `reaper-heavy-duty-leads`

### Store the Credential

```bash
# Update .env with your Attio API key
echo "ATTIO_API_KEY=your-api-key-here" >> .env

# Replace 'your-api-key-here' with your actual key
```

**Verify:**
```bash
source .env
echo "Attio API Key set: $ATTIO_API_KEY"
```

---

## Phase 4: Start the System

Open **3 terminal windows** in the repo directory:

**Terminal 1: API Server**
```bash
source venv/bin/activate
uvicorn reaper.main:app --reload
```
(Should see: `Uvicorn running on http://127.0.0.1:8000`)

**Terminal 2: Celery Worker** (processes tasks)
```bash
source venv/bin/activate
celery -A reaper.core.celery_app worker --loglevel=info
```
(Should see: `Connected to redis://...`)

**Terminal 3: Celery Beat** (schedules daily tasks)
```bash
source venv/bin/activate
celery -A reaper.core.celery_app beat --loglevel=info
```
(Should see: `Scheduler running`)

---

## Phase 5: Trigger First Syncs

Once all 3 terminals are running, trigger syncs:

**Sync GA4:**
```bash
python scripts/sync_ga4.py --client-id heavy-duty-leads
```

Expected output:
```
========================================================================
  Syncing GA4 for heavy-duty-leads
========================================================================

Connecting to GA4...
✅ Successfully connected to GA4 Property 123456789
Fetching daily metrics (last 30 days)...
✅ Fetched 30 days of metrics
Writing to database...
✅ Wrote 30 records to raw_ga4_events table

✅ GA4 Sync Complete!
```

**Sync Attio:**
```bash
python scripts/sync_attio.py --client-id heavy-duty-leads
```

Expected output:
```
========================================================================
  Syncing Attio CRM for heavy-duty-leads
========================================================================

Connecting to Attio...
✅ Successfully connected to Attio workspace
Fetching contacts...
✅ Fetched 247 contacts
Fetching deals...
✅ Fetched 18 deals
Writing to database...
✅ Wrote contacts and deals to database

✅ Attio Sync Complete!
```

---

## Phase 6: Test the Daily Cycle

The system is now running. Here's what happens automatically:

**Daily at 6am (or run manually):**
1. GA4 data syncs (new sessions, conversions)
2. Attio CRM syncs (new contacts, updated deals)
3. Marketing Strategist analyzes data → generates hypotheses
4. Reaper scores hypotheses → selects top decision
5. Heavy Duty Leads receives daily decision email

**Manual test:**

Trigger the daily cycle now:
```bash
# Run Strategist analysis
python scripts/run_strategist.py --client-id heavy-duty-leads

# Check pending decisions
psql $DATABASE_URL << EOF
SELECT hypothesis, priority_score, status
FROM daily_decisions
WHERE client_id = 'heavy-duty-leads'
ORDER BY created_at DESC
LIMIT 5;
EOF
```

---

## Phase 7: Add YouTube (When Ready)

When you're ready to add YouTube data:

```bash
python scripts/add_data_source.py heavy-duty-leads \
  --source youtube \
  --external-id UCHeavyDutyLeads
```

Then update .env with YouTube OAuth credentials and restart the system.

---

## Troubleshooting

### "Client 'heavy-duty-leads' not found"
**Solution:** Run setup script first:
```bash
python scripts/setup_pilot_client.py --auto
```

### "GOOGLE_CREDENTIALS_PATH not set"
**Solution:** Update your .env file:
```bash
echo "GOOGLE_CREDENTIALS_PATH=$HOME/.config/reaper/hdl-service-account.json" >> .env
source .env
```

### "GA4 Property ID invalid"
**Solution:** Update with correct property ID:
```bash
psql $DATABASE_URL << EOF
SELECT external_id FROM data_sources
WHERE client_id = 'heavy-duty-leads' AND source_type = 'ga4';
EOF
```

### "Attio API key rejected"
**Solution:** Verify key in workspace settings:
```bash
# Test the API key
curl -H "Authorization: Bearer $ATTIO_API_KEY" \
  https://api.attio.com/v2/workspaces/me
```

### Sync jobs not running
**Solution:** Check Celery worker is running (Terminal 2):
```bash
# Should show active tasks
celery -A reaper.core.celery_app inspect active
```

---

## What's Next

- ✅ Client created
- ✅ Data sources connected
- ✅ System running daily cycle
- ⏭️ Add YouTube when ready
- ⏭️ Monitor first week of data
- ⏭️ Approve first daily decisions

**Monitoring Dashboard:**
```
http://localhost:8000/api/clients/heavy-duty-leads/decisions
```

**Check system health:**
```bash
python verify_setup.py
```

---

## Quick Reference

| Item | Location |
|------|----------|
| Client ID | `heavy-duty-leads` |
| GA4 Property | Update in Phase 2 |
| Attio API Key | In `.env` |
| API Docs | `http://localhost:8000/docs` |
| Logs | Terminal output (3 windows) |
| Database | `$DATABASE_URL` |

**You're now ready to run The Reaper for Heavy Duty Leads!**
