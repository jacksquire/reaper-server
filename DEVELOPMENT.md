# The Reaper - Development Guide

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 16+
- Redis (optional for local dev, required for production)

### Initial Setup

```bash
# Make setup script executable
chmod +x setup_dev.sh

# Run setup
./setup_dev.sh
```

This will:
1. Create a Python virtual environment
2. Install all dependencies
3. Create the PostgreSQL database
4. Run database migrations
5. Test the connection

### Environment Configuration

Edit `.env` with your API keys:

```bash
# LLM APIs (required)
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...

# Data sources (add as needed)
ATTIO_API_KEY=...
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
DATAFORSEO_LOGIN=...
SE_RANKING_API_KEY=...
```

## Running The Reaper

### Terminal 1: FastAPI Server

```bash
uvicorn reaper.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive API documentation.

### Terminal 2: Celery Worker

```bash
celery -A reaper.core.celery_app worker --loglevel=info
```

This processes background tasks like data syncing, experiment analysis, etc.

### Terminal 3: Celery Beat (Scheduler)

```bash
celery -A reaper.core.celery_app beat --loglevel=info
```

This triggers scheduled jobs (daily syncs, Reaper decision cycle, etc.)

## Initializing a Client

The first pilot client is "Heavy Duty Leads" - an agency lead generation brand.

```bash
python scripts/init_client.py \
    --id heavy_duty_leads \
    --name "Heavy Duty Leads" \
    --industry "Lead Generation" \
    --website "https://heavydutyleads.com" \
    --monthly-revenue 50000 \
    --risk-tolerance medium
```

This creates:
- Client record in `clients` table
- Empty data sources (YouTube, GA4, Attio, etc.) to be configured

## API Endpoints

### Dashboard
- `GET /api/clients` - List all clients
- `GET /api/clients/{id}` - Get client details
- `GET /api/clients/{id}/experiments` - List experiments
- `GET /api/clients/{id}/decisions` - List daily decisions

### Analytics
- `GET /api/clients/{id}/metrics/daily` - Daily metrics
- `GET /api/clients/{id}/metrics/sources` - Metrics by source
- `GET /api/clients/{id}/keywords` - Keyword performance
- `GET /api/clients/{id}/pipeline` - CRM pipeline

### Webhooks
- `POST /api/webhooks/approve-decision/{id}` - Approve a decision
- `POST /api/webhooks/reject-decision/{id}` - Reject a decision
- `POST /api/webhooks/trigger-sync/{client_id}/{source}` - Manual sync
- `POST /api/webhooks/trigger-analysis/{client_id}` - Run strategist

## Running Tests

```bash
# Test database connection
python scripts/test_db.py

# Test event bus
python scripts/test_events.py

# Test memory system
python scripts/test_memory.py

# Run pytest suite
pytest tests/

# With coverage
pytest --cov=reaper tests/
```

## Project Structure

```
reaper-server/
├── reaper/
│   ├── agents/           # AI agents (Reaper, Growth, Content, Strategist)
│   ├── integrations/     # Data source integrations
│   ├── models/           # SQLAlchemy ORM models
│   ├── core/             # Core infrastructure (database, events, memory, config)
│   ├── api/              # FastAPI routes and endpoints
│   ├── workers/          # Celery background tasks
│   └── main.py           # FastAPI application entry point
│
├── alembic/              # Database migrations
├── scripts/              # Utility scripts
├── tests/                # Test suite
└── README.md             # Project README
```

## Key Components

### Agents

1. **The Reaper (Orchestrator)**
   - File: `reaper/agents/orchestrator.py`
   - Role: Synthesizes daily decisions, coordinates other agents
   - Model: Claude Opus 4.5

2. **Growth Engine**
   - File: `reaper/agents/growth_engine.py`
   - Role: Designs A/B tests, deploys variants, analyzes results
   - Model: Claude Sonnet 4.5 (Haiku for routine tasks)

3. **Content Engine**
   - File: `reaper/agents/content_engine.py`
   - Role: Generates content in client's authentic voice
   - Model: Claude Sonnet 4.5 (Opus for critical content)

4. **Marketing Strategist**
   - File: `reaper/agents/marketing_strategist.py`
   - Role: Analyzes data, detects anomalies, generates hypotheses
   - Model: Claude Opus 4.5

### Event Bus

- File: `reaper/core/events.py`
- Mechanism: PostgreSQL LISTEN/NOTIFY
- Pattern: Event-driven agent coordination
- Events: hypothesis_proposed, experiment_approved, experiment_concluded, etc.

### Memory System

- File: `reaper/core/memory.py`
- Backend: Qdrant vector database (via mem0ai)
- Types: experiment_result, voice_dna, strategic_context, client_preference
- Features: Semantic search, cross-client learning (anonymized, opt-in)

### Database

- File: `reaper/core/database.py`
- Type: PostgreSQL 16
- Migrations: `alembic/versions/`
- Models: `reaper/models/`

## Implementing TODO Items

### 1. WordPress Integration (Growth Engine)

Location: `reaper/agents/growth_engine.py:deploy_variant()`

```python
def deploy_cta_variant(self, page_id: str, variant_text: str) -> str:
    """Deploy CTA variant to WordPress via REST API."""
    # TODO: Implement WordPress API integration
    # 1. Load WordPress URL and API token from data source config
    # 2. Fetch current page content
    # 3. Update CTA element
    # 4. Set experiment metadata as post meta
    # 5. Return variant ID
```

### 2. YouTube Transcript Extraction (Content Engine + Workers)

Location: `reaper/workers/sync_worker.py:sync_youtube_task()`

```python
async def sync_youtube_task(client_id: str, data_source_id: int):
    """Sync YouTube transcripts for Voice DNA extraction."""
    # TODO: Implement YouTube integration
    # 1. Load YouTube channel ID from data_source config
    # 2. Fetch recent videos (last 30 days)
    # 3. Download transcripts using youtube-transcript-api
    # 4. Store to raw_youtube_videos table
    # 5. Trigger Voice DNA extraction in Content Engine
```

### 3. GA4 Data Sync (Workers)

Location: `reaper/workers/sync_worker.py:sync_ga4_task()`

```python
async def sync_ga4_task(client_id: str, data_source_id: int):
    """Sync GA4 metrics to warehouse."""
    # TODO: Implement GA4 integration
    # 1. Load GA4 property ID from data_source config
    # 2. Use Google Analytics Data API
    # 3. Fetch daily metrics (traffic sources, conversions)
    # 4. Store to raw_ga4_events and fact_traffic_daily tables
```

### 4. Attio CRM Sync (Workers)

Location: `reaper/workers/sync_worker.py:sync_attio_task()`

```python
async def sync_attio_task(client_id: str, data_source_id: int):
    """Sync Attio CRM data to warehouse."""
    # TODO: Implement Attio integration
    # 1. Load Attio API key from data_source config
    # 2. Fetch contacts, deals, and companies
    # 3. Store to raw_crm_contacts and raw_crm_deals tables
    # 4. Calculate pipeline metrics (fact_pipeline_daily)
```

## Development Workflow

### Making Changes

1. Create a feature branch:
   ```bash
   git checkout -b feat/your-feature
   ```

2. Make changes, test locally:
   ```bash
   pytest tests/
   ```

3. Commit with semantic message:
   ```bash
   git commit -m "feat: implement WordPress integration"
   ```

### Code Quality

The project uses:
- **ruff**: Linting and formatting
- **mypy**: Type checking
- **pytest**: Testing framework

Run before committing:
```bash
ruff check . && mypy reaper && pytest tests/
```

## Database Migrations

Create a new migration:
```bash
alembic revision --autogenerate -m "describe changes"
```

Apply migrations:
```bash
alembic upgrade head
```

View migration history:
```bash
alembic history
```

## Debugging

### Enable verbose logging

Set in `.env`:
```bash
LOG_LEVEL=DEBUG
```

### Check event flow

```bash
# Query event history
psql reaper_dev -c "SELECT * FROM events ORDER BY created_at DESC LIMIT 10;"
```

### Check memory system

```python
from reaper.core.memory import get_memory

memory = get_memory()
results = memory.search("testimonials pricing page conversion")
for result in results:
    print(result)
```

### Database queries

```bash
# Connect to database
psql reaper_dev

# Useful queries
SELECT * FROM clients;
SELECT * FROM experiments WHERE client_id = 'heavy_duty_leads';
SELECT * FROM daily_decisions WHERE status = 'pending';
```

## Deployment

See `README.md` for Railway deployment instructions.

## Next Steps

1. **Week 1-2**: Complete infrastructure setup (database, migrations, event bus)
2. **Week 3-4**: Implement Reaper agent decision synthesis
3. **Week 5-7**: Build Growth Engine (A/B testing)
4. **Week 8-9**: Build Marketing Strategist (data analysis)
5. **Week 10-12**: Build Content Engine (voice DNA)
6. **Week 13-14**: Multi-client scaling and integration testing

## Support

Questions or issues? Check:
- `README.md` for project overview
- Plan file at `/Users/Work/.claude/plans/mellow-herding-lecun.md` for architecture
- Existing agent implementations for patterns

