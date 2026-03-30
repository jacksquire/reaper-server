# The Reaper: Autonomous Marketing Operations System
**Architecture Document**

## Quick Reference
- **Repository**: `/Users/Work/Coding/reaper-server`
- **Status**: Phase 1 - Infrastructure Setup
- **Timeline**: 14 weeks to production-ready MVP
- **Pilot Client**: Heavy Duty Leads

## Folder Structure
```
reaper-server/
├── reaper/
│   ├── __init__.py
│   ├── agents/              # AI agents (Orchestrator, Growth, Content, Strategist)
│   ├── integrations/        # External API clients
│   ├── models/              # SQLAlchemy ORM models
│   ├── core/                # Database, Celery, Event bus, Memory
│   ├── api/                 # FastAPI endpoints
│   └── workers/             # Celery background tasks
│
├── alembic/                 # Database migrations
├── scripts/                 # Utility and testing scripts
├── tests/                   # Unit and integration tests
├── .github/workflows/       # CI/CD (Railway auto-deploy)
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project metadata
├── .env.example            # Environment template
├── docker-compose.yml      # Local dev setup
└── README.md               # Project overview
```

## Current Phase: Infrastructure (Weeks 1-2)

### VPS Deployment
- **Database**: PostgreSQL 16 + Redis (Docker Compose on VPS)
- **Application**: Python FastAPI (uvicorn on VPS)
- **Task Queue**: Celery + Redis (on VPS)
- **Vector DB**: Qdrant (local dev, or on VPS for production)
- **Monitoring**: Sentry (optional), logs via journalctl

### Checklist
- [ ] VPS databases configured (PostgreSQL + Redis Docker Compose)
- [ ] Git repo initialized with folder structure ✅
- [ ] Python virtual environment set up
- [ ] Alembic initialized with core schema
- [ ] Database models defined (Client, DataSource, SyncJob, Experiment)
- [ ] Qdrant + mem0ai configured locally
- [ ] PostgreSQL event bus working (test script)
- [ ] Environment variables configured for VPS
- [ ] All connection tests passing

## See Also
- Implementation Plan: `/Users/Work/Vaults/PersonalOS` (captured from user input)
- Reference Code: `whoop_sync.py`, `codex_background_runner.py`
