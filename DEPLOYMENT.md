# The Reaper - Deployment Guide

**Status:** Ready for local development and Railway deployment
**Environment:** Python 3.11+, PostgreSQL 16, Redis

---

## Local Development Setup

### 1. Prerequisites

Ensure you have:
- Python 3.11+
- PostgreSQL 16 (or Docker)
- Redis (or Docker)
- Git

### 2. Clone and Install

```bash
git clone <repository>
cd reaper-server

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

### 3. Database Setup

**Option A: Local PostgreSQL**
```bash
createdb reaper
export DATABASE_URL="postgresql://user:password@localhost/5432/reaper"

# Run migrations
alembic upgrade head
```

**Option B: Docker**
```bash
docker run -d \
  --name reaper-postgres \
  -e POSTGRES_DB=reaper \
  -e POSTGRES_PASSWORD=secret \
  -p 5432:5432 \
  postgres:16

export DATABASE_URL="postgresql://postgres:secret@localhost:5432/reaper"
alembic upgrade head
```

### 4. Redis Setup

**Option A: Local Redis**
```bash
redis-server
export REDIS_URL="redis://localhost:6379/0"
```

**Option B: Docker**
```bash
docker run -d \
  --name reaper-redis \
  -p 6379:6379 \
  redis:latest

export REDIS_URL="redis://localhost:6379/0"
```

### 5. Environment Variables

Create `.env` file (or add to shell):
```bash
# Application
ENVIRONMENT=development
SECRET_KEY=your-random-64-char-key-here

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/reaper
REDIS_URL=redis://localhost:6379/0

# LLM APIs
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...

# Google APIs (optional for full integration)
GOOGLE_CREDENTIALS_PATH=~/.config/reaper/google-service-account.json

# YouTube OAuth (optional)
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...

# GA4 (optional)
GA4_PROPERTY_ID=123456

# Attio CRM (optional)
ATTIO_API_KEY=...

# Memory System
QDRANT_URL=http://localhost:6333  # or managed Qdrant
MEM0_API_KEY=...  # For cloud-hosted Qdrant
```

### 6. Start Local Services (3 Terminal Windows)

**Terminal 1: FastAPI Server**
```bash
cd reaper-server
source venv/bin/activate
export $(cat .env | xargs)
uvicorn reaper.main:app --reload --port 8000
```
- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

**Terminal 2: Celery Worker**
```bash
cd reaper-server
source venv/bin/activate
export $(cat .env | xargs)
celery -A reaper.core.celery_app worker --loglevel=info --concurrency=4
```

**Terminal 3: Celery Beat (Scheduler)**
```bash
cd reaper-server
source venv/bin/activate
export $(cat .env | xargs)
celery -A reaper.core.celery_app beat --loglevel=info
```

### 7. Verify Setup

```bash
# Health check
curl http://localhost:8000/health

# API docs
open http://localhost:8000/docs

# Run tests
pytest tests/ -v

# Run tests with coverage
pytest tests/ --cov=reaper --cov-report=html
```

---

## Railway Deployment

### 1. Create Railway Project

```bash
# Install Railway CLI
curl -fsSL https://railway.app/install.sh | sh

# Login
railway login

# Create project
railway init
```

### 2. Add Services

```bash
# PostgreSQL database
railway add --database postgres

# Redis cache
railway add --database redis

# Push code
railway up
```

### 3. Configure Environment Variables

In Railway dashboard: **Project → Variables**

Add all variables from `.env` file (see Local Development section)

### 4. Deploy FastAPI Server

Create `Procfile`:
```
web: gunicorn reaper.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
```

Create `railway.toml`:
```toml
[build]
buildpacks = ["nixpacks"]
start = "gunicorn reaper.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker"
```

### 5. Deploy Workers (Separate Services)

**Service: celery-worker**
```toml
[build]
buildpacks = ["nixpacks"]
start = "celery -A reaper.core.celery_app worker --loglevel=info --concurrency=4"
```

**Service: celery-beat**
```toml
[build]
buildpacks = ["nixpacks"]
start = "celery -A reaper.core.celery_app beat --loglevel=info"
```

### 6. Set up CI/CD

Create `.github/workflows/deploy.yml`:
```yaml
name: Deploy to Railway
on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -e ".[dev]"
      - run: pytest tests/

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - run: |
          curl -fsSL https://railway.app/install.sh | sh
          railway up --detach
        env:
          RAILWAY_TOKEN: ${{ secrets.RAILWAY_TOKEN }}
```

### 7. Verify Deployment

```bash
# Check services
railway logs

# Check health
curl https://reaper-<your-railway-app>.railway.app/health

# Check API docs
https://reaper-<your-railway-app>.railway.app/docs
```

---

## Integration Setup

### YouTube OAuth Flow

1. Go to Google Cloud Console
2. Create OAuth 2.0 credentials (Desktop application)
3. Add to `.env`:
   ```bash
   YOUTUBE_CLIENT_ID=your-client-id
   YOUTUBE_CLIENT_SECRET=your-client-secret
   ```
4. First sync will prompt for authorization
5. Tokens cached in `~/.config/reaper/tokens/youtubeintegration.json`

### GA4 Service Account

1. Go to Google Cloud Console
2. Create Service Account
3. Create JSON key
4. Download and save to `~/.config/reaper/google-service-account.json`
5. Add to `.env`:
   ```bash
   GOOGLE_CREDENTIALS_PATH=~/.config/reaper/google-service-account.json
   ```

### Attio CRM Setup

1. Login to Attio workspace
2. Go to Settings → Integrations → API Keys
3. Generate API key
4. Add to `.env`:
   ```bash
   ATTIO_API_KEY=your-api-key
   ```

---

## Monitoring and Logging

### Structured Logging

Configured via `reaper.core.config` with structlog:
```python
import structlog
logger = structlog.get_logger()

logger.info("experiment_deployed", experiment_id=123, client_id="heavy_duty_leads")
```

### Error Tracking (Sentry)

Optional but recommended:
```bash
pip install sentry-sdk
```

Add to `.env`:
```bash
SENTRY_DSN=https://...@sentry.io/...
```

Initialize in `reaper/main.py`:
```python
import sentry_sdk
sentry_sdk.init(dsn=settings.sentry_dsn)
```

### Metrics and Dashboards

Expose Prometheus metrics endpoint:
```python
from prometheus_client import Counter, start_http_server

experiment_counter = Counter('experiments_total', 'Total experiments')
```

---

## Database Maintenance

### Backups

**PostgreSQL Backup:**
```bash
pg_dump $DATABASE_URL > backup.sql

# Schedule via cron (Daily 2am):
0 2 * * * pg_dump $DATABASE_URL | gzip > /backups/reaper_$(date +\%Y\%m\%d).sql.gz
```

**Railway Managed Backups:**
- Automatic daily snapshots
- 30-day retention
- Dashboard: Project → Database → Backups

### Query Performance

Monitor slow queries:
```sql
-- Enable slow query logging
ALTER SYSTEM SET log_min_duration_statement = 1000;

-- Check slow queries
SELECT mean_exec_time, calls, query
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
```

---

## Troubleshooting

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000
# Kill process
kill -9 <PID>

# Or use different port
uvicorn reaper.main:app --port 8001
```

### Redis Connection Issues
```bash
# Test Redis connection
redis-cli ping
# Should return: PONG

# Check if Redis is running
ps aux | grep redis-server
```

### Database Migration Issues
```bash
# Check migration status
alembic current
alembic history

# Rollback migration
alembic downgrade -1

# Create new migration
alembic revision --autogenerate -m "description"
```

### Celery Worker Not Picking Up Tasks
```bash
# Check Celery status
celery -A reaper.core.celery_app inspect active

# Check worker heartbeat
celery -A reaper.core.celery_app inspect ping

# Purge queue (careful!)
celery -A reaper.core.celery_app purge
```

---

## Performance Tuning

### Database Optimization
```sql
-- Create indexes on frequently queried columns
CREATE INDEX idx_experiments_client_status
  ON experiments(client_id, status);

CREATE INDEX idx_observations_experiment_date
  ON observations(experiment_id, observation_date);

-- Analyze query plans
EXPLAIN ANALYZE SELECT * FROM fact_traffic_daily
  WHERE client_id = 'heavy_duty_leads'
  AND fact_date >= CURRENT_DATE - 30;
```

### Celery Optimization
```python
# Adjust concurrency based on CPU cores
celery worker --concurrency=8  # For 8-core machines

# Adjust prefetch multiplier for large tasks
celery worker --prefetch-multiplier=2

# Use gevent for I/O-bound tasks
celery worker --pool=gevent --concurrency=100
```

### API Optimization
```python
# Enable caching headers
@app.get("/api/clients/{id}/metrics/daily")
def get_metrics(id: str, response: Response):
    response.headers["Cache-Control"] = "public, max-age=3600"
    return {...}

# Enable compression
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

---

## Security Checklist

- [ ] Change `SECRET_KEY` to random 64-character string
- [ ] Enable HTTPS in production
- [ ] Set `ENVIRONMENT=production` in Railway
- [ ] Configure CORS properly (don't use `["*"]`)
- [ ] Rotate API keys regularly
- [ ] Enable database encryption at rest
- [ ] Set up VPN/private networking for database
- [ ] Enable audit logging for sensitive operations
- [ ] Configure rate limiting on public endpoints
- [ ] Set up WAF (Web Application Firewall) for DDoS protection

---

## Cost Estimation

**Railway Pricing (estimated for 3 clients):**
- PostgreSQL: $7/month (shared)
- Redis: $5/month (shared)
- Web dyno: $5/month (0.5 CPU)
- Worker dynos: $15/month (2x shared)
- **Total: ~$32/month base**

Scales linearly with:
- Storage growth (1GB = ~$0.50/month)
- Network bandwidth usage
- Compute for peak traffic

---

## Getting Help

### Documentation
- Agent docs: See AGENTS.md
- API docs: http://localhost:8000/docs (interactive)
- Database schema: alembic/versions/001_initial_schema.py
- Configuration: reaper/core/config.py

### Debugging
```bash
# Verbose logging
export LOG_LEVEL=DEBUG
celery -A reaper.core.celery_app worker --loglevel=debug

# Database console
psql $DATABASE_URL

# Redis console
redis-cli

# FastAPI logging
# Set in reaper/core/config.py: log_level = "DEBUG"
```

---

Generated: 2026-03-26
Phase 1 Complete - Ready for Deployment
