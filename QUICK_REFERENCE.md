# The Reaper - Quick Reference Card

## 🚀 Get Started in 30 Minutes

```bash
# 1. Set up (5 min)
python3 -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# 2. Database (10 min)
# PostgreSQL: createdb reaper_dev
# OR Docker: docker run -d --name reaper-postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16
export DATABASE_URL="postgresql://localhost/reaper_dev"
alembic upgrade head

# 3. Environment (5 min)
cp .env.example .env
# Edit .env - add ANTHROPIC_API_KEY

# 4. Test (5 min)
pytest tests/ -v

# 5. Run (3 terminals)
Terminal 1: uvicorn reaper.main:app --reload
Terminal 2: celery -A reaper.core.celery_app worker --loglevel=info
Terminal 3: celery -A reaper.core.celery_app beat --loglevel=info
```

---

## 📋 Essential Commands

```bash
# Database
alembic upgrade head              # Run migrations
psql $DATABASE_URL -c "\dt"       # List tables

# Testing
pytest tests/ -v                  # Run all tests
pytest tests/test_agents.py -v    # Run agent tests
pytest tests/ --cov=reaper        # With coverage

# API
curl http://localhost:8000/health
curl http://localhost:8000/api/clients
curl http://localhost:8000/docs   # Interactive docs

# Celery
celery -A reaper.core.celery_app inspect active
celery -A reaper.core.celery_app call reaper.workers.agent_worker.run_marketing_strategist
```

---

## 🏗️ Project Structure

```
reaper-server/
├── reaper/agents/               # 4 AI agents
├── reaper/integrations/         # Data source connectors
├── reaper/api/                  # FastAPI endpoints
├── reaper/workers/              # Background tasks
├── reaper/core/                 # Infrastructure
├── reaper/models/               # Database ORM
├── tests/                       # Test suite (40+ tests)
├── alembic/                     # Migrations
├── pyproject.toml               # Dependencies
└── .env.example                 # Environment template
```

---

## 🔧 Key Files

| File | Purpose |
|------|---------|
| `IMMEDIATE_NEXT_STEPS.md` | Detailed setup guide |
| `DEPLOYMENT.md` | Local & Railway deployment |
| `PHASE_1_COMPLETION.md` | Phase 1 summary |
| `IMPLEMENTATION_STATUS.md` | Current status report |
| `pyproject.toml` | Dependencies (install with `-e ".[dev]"`) |
| `.env.example` | Template (copy to `.env` and edit) |

---

## ⚙️ Configuration

**Required Environment Variables:**
- `ANTHROPIC_API_KEY` - Claude API key (required)
- `DATABASE_URL` - PostgreSQL connection (default: postgresql://localhost/reaper_dev)
- `REDIS_URL` - Redis connection (optional, default: redis://localhost:6379/0)

**Optional (for integrations):**
- `YOUTUBE_CLIENT_ID` / `YOUTUBE_CLIENT_SECRET` - YouTube OAuth
- `GOOGLE_CREDENTIALS_PATH` - GA4 service account JSON
- `ATTIO_API_KEY` - Attio CRM API key

---

## 🧪 Test Everything

```bash
# Agents load
python -c "from reaper.agents import ReaperOrchestrator; print('✓')"

# API works
curl http://localhost:8000/health | jq

# Database connects
psql $DATABASE_URL -c "SELECT 1"

# Tests pass
pytest tests/ -q
```

---

## 📈 Daily System Schedule (UTC)

| Time | Task |
|------|------|
| 13:00 | sync_all_youtube |
| 13:15 | sync_all_ga4 |
| 13:30 | run_daily_transforms |
| 14:00 | run_marketing_strategist |
| 14:30 | run_reaper_synthesis |
| Every 4h | monitor_experiments |

---

## 🎯 What's Ready

✅ All 4 agents (Reaper, Growth, Content, Strategist)
✅ 15+ API endpoints
✅ 40+ unit tests
✅ Database schema + migrations
✅ Celery task queue + scheduler
✅ Event-driven architecture
✅ Integration stubs (YouTube, GA4, Attio)
✅ Persistent memory system
✅ Heavy Duty Leads pilot client

---

## ⚠️ Before You Start

- [ ] Python 3.11+ installed
- [ ] PostgreSQL or Docker available
- [ ] ANTHROPIC_API_KEY obtained
- [ ] .env file created from .env.example
- [ ] Virtual environment created

---

## 🆘 Common Issues

**"No module named 'sqlalchemy'"**
→ Run `pip install -e ".[dev]"`

**"psycopg2.OperationalError: could not translate host name"**
→ Ensure PostgreSQL is running or use Docker

**"ModuleNotFoundError" in tests**
→ Run `pip install -e ".[dev]"` and activate venv

**Celery worker won't connect**
→ Ensure Redis is running or start with Docker

---

## 📚 Documentation

- **Setup:** IMMEDIATE_NEXT_STEPS.md
- **Deployment:** DEPLOYMENT.md
- **Status:** IMPLEMENTATION_STATUS.md
- **Phase 1:** PHASE_1_COMPLETION.md
- **API:** http://localhost:8000/docs (live)

---

## 🎓 Key Concepts

- **Agents:** Claude-powered autonomous components (orchestrator, growth, content, strategist)
- **Event Bus:** PostgreSQL LISTEN/NOTIFY for agent communication
- **Memory:** Qdrant vector DB for semantic search of learnings
- **Workers:** Celery tasks for background processing
- **API:** FastAPI endpoints for client interaction + webhooks
- **Database:** PostgreSQL with 10 core tables, client_id partitioning

---

## ✨ Success = This Works

```bash
# Terminal 1
uvicorn reaper.main:app --reload
# → "Uvicorn running on http://127.0.0.1:8000"

# Terminal 2
celery -A reaper.core.celery_app worker --loglevel=info
# → "[*] Ready to accept tasks"

# Terminal 3
celery -A reaper.core.celery_app beat --loglevel=info
# → "celery beat v5.3.6 started"

# Another terminal
curl http://localhost:8000/health | jq
# → {"status":"ok"}

# And
pytest tests/ -q
# → 40+ passed
```

---

**Built with:** FastAPI, SQLAlchemy, Celery, PostgreSQL, Anthropic Claude
**Ready for:** Local testing, credential integration, Railway deployment
**Estimated Setup Time:** 30 minutes

👉 Start with: **IMMEDIATE_NEXT_STEPS.md**
