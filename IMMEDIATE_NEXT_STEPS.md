# The Reaper - Immediate Next Steps

**Status:** Phase 1 Complete ✅
**Current Date:** 2026-03-26
**Last Session:** JSON parsing implementation, integration stubs, comprehensive test suite

---

## 📋 Project Status Overview

### What's Ready
- ✅ All 4 agents operational (with JSON response parsing)
- ✅ 15+ FastAPI endpoints complete
- ✅ Celery task queue configured with daily scheduler
- ✅ Integration stubs for YouTube, GA4, Attio (structure complete, awaiting credentials)
- ✅ Comprehensive test suite (40+ tests across 5 modules)
- ✅ PostgreSQL schema and Alembic migrations
- ✅ Event-driven architecture with pub/sub
- ✅ Persistent memory system (Qdrant + mem0ai)
- ✅ Heavy Duty Leads pilot client configured

### What Needs Implementation
- ⏳ Actual API calls in integration stubs (YouTube, GA4, Attio)
- ⏳ Environment variables and API credentials
- ⏳ Local database setup
- ⏳ Railway deployment configuration
- ⏳ GitHub Actions CI/CD pipeline

---

## 🚀 Next Step-by-Step: Local Development Setup

### Step 1: Install Dependencies (5 minutes)

```bash
cd /Users/Work/Coding/reaper-server

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"
```

### Step 2: Database Setup (10 minutes)

**Option A: Local PostgreSQL**
```bash
# If you have PostgreSQL installed:
createdb reaper_dev
export DATABASE_URL="postgresql://localhost/reaper_dev"

# Run migrations
alembic upgrade head
```

**Option B: Docker PostgreSQL**
```bash
# If you have Docker:
docker run -d \
  --name reaper-postgres \
  -e POSTGRES_DB=reaper_dev \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 \
  postgres:16

export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/reaper_dev"
alembic upgrade head
```

### Step 3: Environment Configuration (5 minutes)

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API keys:
# - ANTHROPIC_API_KEY=sk-ant-... (required for testing)
# - OPENAI_API_KEY=sk-proj-... (for embeddings)
# Other keys are optional for Phase 1
```

### Step 4: Run Tests (2 minutes)

```bash
# Verify test suite runs
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=reaper --cov-report=html
```

### Step 5: Start Services (3 terminals)

**Terminal 1: FastAPI Server**
```bash
source venv/bin/activate
export $(cat .env | xargs)
uvicorn reaper.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

**Terminal 2: Celery Worker**
```bash
source venv/bin/activate
export $(cat .env | xargs)
celery -A reaper.core.celery_app worker --loglevel=info --concurrency=4
```

**Terminal 3: Celery Beat (Scheduler)**
```bash
source venv/bin/activate
export $(cat .env | xargs)
celery -A reaper.core.celery_app beat --loglevel=info
```

### Step 6: Verify Everything Works (5 minutes)

```bash
# Health check
curl http://localhost:8000/health

# List available clients
curl http://localhost:8000/api/clients

# View API documentation
open http://localhost:8000/docs
```

---

## 🔑 Credential Setup (For Full Integration)

To enable actual data sync, you'll need:

### YouTube Integration
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create OAuth 2.0 credentials (Desktop application)
3. Download the JSON key
4. Add to `.env`:
   ```bash
   YOUTUBE_CLIENT_ID=your-client-id
   YOUTUBE_CLIENT_SECRET=your-client-secret
   ```

### GA4 Integration
1. Create a Service Account in Google Cloud
2. Create and download a JSON key
3. Add to `.env`:
   ```bash
   GOOGLE_CREDENTIALS_PATH=~/.config/reaper/google-service-account.json
   ```
4. Copy the JSON file to that path

### Attio CRM Integration
1. Log in to your Attio workspace
2. Go to Settings → Integrations → API Keys
3. Generate an API key
4. Add to `.env`:
   ```bash
   ATTIO_API_KEY=your-api-key
   ```

---

## ✅ Verification Checklist

After setup, verify each component:

- [ ] **Database Connection**
  ```bash
  psql $DATABASE_URL -c "SELECT 1"
  ```

- [ ] **Redis Connection** (optional, for caching)
  ```bash
  redis-cli ping
  # Should return: PONG
  ```

- [ ] **FastAPI Server**
  ```bash
  curl http://localhost:8000/health
  # Should return: {"status": "ok"}
  ```

- [ ] **Celery Worker**
  ```bash
  celery -A reaper.core.celery_app inspect active
  # Should show worker status
  ```

- [ ] **Test Suite**
  ```bash
  pytest tests/ -v --tb=short
  # Should pass 40+ tests
  ```

- [ ] **Agent Functionality**
  ```bash
  python -c "from reaper.agents import ReaperOrchestrator; print('✓ Orchestrator loads')"
  python -c "from reaper.agents import GrowthEngine; print('✓ GrowthEngine loads')"
  python -c "from reaper.agents import ContentEngine; print('✓ ContentEngine loads')"
  python -c "from reaper.agents import MarketingStrategist; print('✓ Strategist loads')"
  ```

---

## 📊 Project Structure

```
reaper-server/
├── reaper/                    # Main application
│   ├── agents/               # 4 AI agents (orchestrator, growth, content, strategist)
│   ├── integrations/         # Data source connectors (YouTube, GA4, Attio)
│   ├── models/               # SQLAlchemy ORM models
│   ├── api/                  # FastAPI endpoints (dashboard, webhooks, analytics)
│   ├── workers/              # Celery background tasks (sync, agent, transform)
│   ├── core/                 # Infrastructure (database, events, memory, config)
│   └── main.py              # FastAPI application entry point
│
├── tests/                     # Test suite (40+ tests)
│   ├── test_agents.py        # Agent tests
│   ├── test_api.py           # API endpoint tests
│   ├── test_integrations.py  # Integration tests
│   ├── test_workers.py       # Worker tests
│   └── conftest.py           # Pytest fixtures
│
├── alembic/                   # Database migrations
├── scripts/                   # Utility scripts
├── pyproject.toml            # Project configuration (dependencies, tools)
├── setup_dev.sh              # Development setup script
├── DEPLOYMENT.md             # Deployment guide
├── PHASE_1_COMPLETION.md     # Phase 1 summary
└── README.md                 # Project overview
```

---

## 🎯 Daily Cycle Schedule

Once running locally, the system will execute this schedule (UTC times):

| Time | Task | Purpose |
|------|------|---------|
| 13:00 | sync_all_youtube | Fetch channel videos + transcripts |
| 13:15 | sync_all_ga4 | Fetch traffic metrics |
| 13:30 | run_daily_transforms | Transform raw → fact tables |
| 14:00 | run_marketing_strategist | Analyze metrics, generate hypotheses |
| 14:30 | run_reaper_synthesis | Score hypotheses, create daily decision |
| Every 4h | monitor_experiments | Check guardrails on active tests |

For local testing, you can trigger tasks manually:
```bash
# Trigger strategist analysis
celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_marketing_strategist

# Trigger Reaper synthesis
celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_reaper_synthesis

# Check Celery tasks
celery -A reaper.core.celery_app inspect active
```

---

## 🧪 Testing Examples

### Test Agent JSON Parsing
```python
from reaper.agents import ReaperOrchestrator
from unittest.mock import MagicMock

# Test with markdown JSON
orch = ReaperOrchestrator(client_id="test")
result = orch._extract_and_parse_json('```json\n{"key": "value"}\n```')
assert result == {"key": "value"}

# Test with raw JSON
result = orch._extract_and_parse_json('{"key": "value"}')
assert result == {"key": "value"}

# Test with invalid JSON (returns None, uses defaults)
result = orch._extract_and_parse_json('invalid {json}')
assert result is None
```

### Test API Endpoints
```bash
# Get all clients
curl http://localhost:8000/api/clients | jq

# Get specific client
curl http://localhost:8000/api/clients/test-client-1 | jq

# Get experiments
curl http://localhost:8000/api/clients/test-client-1/experiments | jq

# Get daily decisions
curl http://localhost:8000/api/clients/test-client-1/decisions | jq
```

### Test Data Sync
```bash
# Trigger YouTube sync manually
celery -A reaper.core.celery_app call reaper.workers.sync_worker.sync_youtube_task --args '["test-client-1"]'

# Trigger GA4 sync
celery -A reaper.core.celery_app call reaper.workers.sync_worker.sync_ga4_task --args '["test-client-1"]'

# Check SyncJob status
psql $DATABASE_URL -c "SELECT * FROM sync_jobs ORDER BY created_at DESC LIMIT 5;"
```

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'sqlalchemy'"
**Fix:** Install dependencies with `pip install -e ".[dev]"`

### "psycopg2.OperationalError: could not translate host name 'postgres' to address"
**Fix:** Ensure PostgreSQL is running or use Docker PostgreSQL with correct DATABASE_URL

### "redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379"
**Fix:** Optional - Redis not required for basic testing. Install and start with `redis-server` or use Docker

### "ImportError: cannot import name 'Base' from 'reaper.core.database'"
**Fix:** Ensure all migrations have been applied with `alembic upgrade head`

### Tests fail with "TypeError: can't pickle _thread.RLock"
**Fix:** This is normal in test environment. Tests use mocking to avoid async issues. Run with `pytest tests/ -v --tb=short`

---

## 📈 Next Phase Work

After local verification, the next priorities are:

### Phase 2A: Credential Integration (Week 1)
- [ ] Set up YouTube OAuth flow
- [ ] Obtain GA4 service account credentials
- [ ] Set up Attio API key
- [ ] Implement actual API calls (replace TODO stubs)
- [ ] Test end-to-end data sync

### Phase 2B: Railway Deployment (Week 2)
- [ ] Create Railway project
- [ ] Add PostgreSQL and Redis services
- [ ] Configure environment variables in Railway
- [ ] Set up GitHub Actions CI/CD
- [ ] Deploy and monitor first production run

### Phase 2C: End-to-End Testing (Week 3)
- [ ] Run first full daily cycle
- [ ] Deploy test experiment to Heavy Duty Leads
- [ ] Monitor experiment through completion
- [ ] Verify decision email delivery
- [ ] Capture learnings to persistent memory

---

## 📞 Support Resources

**Documentation:**
- `DEPLOYMENT.md` - Full deployment guide for local and Railway
- `PHASE_1_COMPLETION.md` - Phase 1 completion summary
- `QUICKSTART.md` - Quick start guide
- API docs: http://localhost:8000/docs (when server is running)

**Key Files:**
- `pyproject.toml` - Dependencies and tool configuration
- `.env.example` - Template for environment variables
- `setup_dev.sh` - Automated setup script

**Debug Utilities:**
```bash
# Check database schema
psql $DATABASE_URL -c "\dt"

# View events
psql $DATABASE_URL -c "SELECT * FROM events LIMIT 10;"

# Check Celery workers
celery -A reaper.core.celery_app inspect active_queues

# View logs
tail -f /var/log/reaper/*.log  # If logging is configured
```

---

## ✨ Success Indicators

You'll know the system is working correctly when:

1. **Local Setup**
   - FastAPI server starts without errors
   - `curl http://localhost:8000/health` returns `{"status": "ok"}`
   - `pytest tests/ -v` shows 40+ passing tests

2. **Agents**
   - All 4 agents can be imported without errors
   - JSON parsing handles both markdown and raw JSON
   - Fallback defaults prevent crashes on malformed responses

3. **API**
   - All 15+ endpoints respond with proper status codes
   - Can list clients, experiments, and decisions
   - Webhooks can be called manually

4. **Workers**
   - Celery worker shows active status
   - Tasks can be called from Python or CLI
   - SyncJobs are created in database

5. **Data**
   - Database migrations complete successfully
   - Test data (Heavy Duty Leads) is loaded
   - Can query from database via psql

---

**Generated:** 2026-03-26
**Ready for:** Local testing and manual verification
**Estimated Time to Deploy:** 2-3 hours for local setup, 1 hour for Railway deployment

Good luck! 🚀
