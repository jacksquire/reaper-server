# The Reaper - Autonomous Marketing Operations System

A 24/7 autonomous marketing system with four specialized AI agents that observe client data, generate hypotheses, execute experiments, and compound learnings into persistent memory.

## Overview

The Reaper presents "one decision per day" to each client while running continuous optimizations in the background.

### Four Specialized Agents

1. **The Reaper (Orchestrator)** - Claude Opus 4.5
   - Synthesizes one daily decision per client
   - Coordinates other agents via event bus
   - Queries persistent memory for precedents
   - Applies 5-dimension quality gates

2. **Growth Engine** - Claude Sonnet 4.5 / Haiku
   - Designs and executes A/B tests
   - Deploys variants programmatically (WordPress, email, ads)
   - Monitors statistical significance
   - Captures learnings to memory

3. **Content Engine** - Claude Sonnet 4.5 / Opus
   - Extracts Voice DNA from YouTube transcripts
   - Generates content in client's authentic voice
   - Self-scores voice matching (target: ≥85)
   - Iterates until quality threshold met

4. **Marketing Strategist** - Claude Opus 4.5
   - Analyzes full-funnel data warehouse metrics
   - Detects anomalies (>15% week-over-week changes)
   - Generates testable hypotheses
   - Surfaces opportunities to Reaper

## Tech Stack

- **Runtime:** Python 3.11+, FastAPI, Celery + Redis
- **Database:** PostgreSQL 16 with pgvector for embeddings
- **Memory:** Qdrant vector database (via mem0ai)
- **AI/LLM:** Claude (Anthropic), OpenAI embeddings
- **Deployment:** Railway.app

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16+
- Redis

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/reaper-server.git
cd reaper-server

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -e ".[dev]"

# Copy environment config
cp .env.example .env
# Edit .env with your credentials
```

### Database Setup

```bash
# Create database
createdb reaper

# Run migrations
alembic upgrade head
```

### Running the Server

```bash
# Start FastAPI server
uvicorn reaper.main:app --reload

# In another terminal, start Celery worker
celery -A reaper.core.celery_app worker --loglevel=info

# Start Celery beat scheduler
celery -A reaper.core.celery_app beat --loglevel=info
```

### Initialize First Client

```bash
python scripts/init_client.py \
    --id heavy_duty_leads \
    --name "Heavy Duty Leads" \
    --industry "Lead Generation" \
    --website "https://heavydutyleads.com" \
    --youtube-channel "UC..." \
    --ga4-property "123456789"
```

## API Endpoints

### Dashboard
- `GET /api/clients` - List all clients
- `GET /api/clients/{id}` - Get client details
- `GET /api/clients/{id}/experiments` - List experiments
- `GET /api/clients/{id}/decisions` - List daily decisions

### Analytics
- `GET /api/clients/{id}/metrics/daily` - Daily traffic metrics
- `GET /api/clients/{id}/metrics/sources` - Metrics by traffic source
- `GET /api/clients/{id}/keywords` - Keyword performance
- `GET /api/clients/{id}/pipeline` - CRM pipeline metrics

### Webhooks
- `POST /api/webhooks/approve-decision/{id}` - Approve a decision
- `POST /api/webhooks/reject-decision/{id}` - Reject a decision
- `POST /api/webhooks/trigger-sync/{client_id}/{source}` - Trigger data sync
- `POST /api/webhooks/trigger-analysis/{client_id}` - Run strategist analysis
- `POST /api/webhooks/trigger-reaper/{client_id}` - Run Reaper cycle

## Testing

```bash
# Test database connection
python scripts/test_db.py

# Test event bus
python scripts/test_events.py

# Test memory system
python scripts/test_memory.py

# Run pytest
pytest
```

## Project Structure

```
reaper-server/
├── reaper/
│   ├── agents/           # AI agents
│   │   ├── orchestrator.py
│   │   ├── growth_engine.py
│   │   ├── content_engine.py
│   │   └── marketing_strategist.py
│   │
│   ├── integrations/     # External service integrations
│   │   └── base.py       # OAuth 2.0 base class
│   │
│   ├── models/           # SQLAlchemy models
│   │   ├── client.py
│   │   ├── experiment.py
│   │   ├── warehouse.py
│   │   └── events.py
│   │
│   ├── core/             # Core infrastructure
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── celery_app.py
│   │   ├── memory.py
│   │   └── events.py
│   │
│   ├── api/              # FastAPI routes
│   │   ├── dashboard.py
│   │   ├── webhooks.py
│   │   └── analytics.py
│   │
│   └── workers/          # Celery tasks
│       ├── sync_worker.py
│       ├── agent_worker.py
│       └── transform_worker.py
│
├── alembic/              # Database migrations
├── scripts/              # Utility scripts
└── tests/                # Test suite
```

## Environment Variables

See `.env.example` for all configuration options:

- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `ANTHROPIC_API_KEY` - Claude API key
- `OPENAI_API_KEY` - OpenAI API key (for embeddings)
- `YOUTUBE_CLIENT_ID/SECRET` - YouTube OAuth credentials
- `GOOGLE_APPLICATION_CREDENTIALS` - GA4/GSC service account
- `ATTIO_API_KEY` - Attio CRM API key

## License

MIT
