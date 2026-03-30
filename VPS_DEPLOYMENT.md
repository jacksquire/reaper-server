# VPS Deployment Guide

Deploy The Reaper on your VPS using Docker Compose.

## Prerequisites

- Ubuntu 20.04+ (or similar Linux)
- Docker & Docker Compose installed
- Domain name (for API + webhooks)
- 4GB+ RAM, 20GB+ disk space recommended

## Setup Steps

### 1. Install Docker & Docker Compose

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

### 2. Clone Repository

```bash
git clone https://github.com/yourusername/reaper-server.git
cd reaper-server
```

### 3. Configure Environment

```bash
# Copy example to .env and edit with your values
cp .env.example .env
nano .env

# Critical variables to change:
# - POSTGRES_PASSWORD
# - REDIS_PASSWORD
# - QDRANT_API_KEY
# - ANTHROPIC_API_KEY
# - All integration API keys
# - API_BASE_URL (your domain)
```

### 4. Start Services

```bash
# Production: Start PostgreSQL, Redis, Qdrant
docker-compose up -d postgres redis qdrant

# Verify health
docker-compose ps
docker-compose logs postgres  # Should see "ready to accept connections"
```

### 5. Initialize Database

```bash
# Create Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Verify tables created
psql postgresql://reaper:${POSTGRES_PASSWORD}@localhost:5432/reaper_prod -c "\dt"
```

### 6. Start Application Services

```bash
# In separate terminals (or use systemd units for production):

# Terminal 1: FastAPI server
python -m uvicorn reaper.api.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Celery worker
celery -A reaper.core.celery_app worker -l info

# Terminal 3: Celery beat (scheduler)
celery -A reaper.core.celery_app beat -l info
```

### 7. (Production) Use Systemd Services

Create systemd unit files for automatic startup:

```bash
# /etc/systemd/system/reaper-api.service
[Unit]
Description=The Reaper API Server
After=network.target docker.service
Wants=docker.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/reaper-server
EnvironmentFile=/home/ubuntu/reaper-server/.env
ExecStart=/home/ubuntu/reaper-server/venv/bin/python -m uvicorn reaper.api.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Same pattern for `reaper-worker.service` and `reaper-beat.service`.

### 8. Setup Reverse Proxy (Nginx)

```nginx
# /etc/nginx/sites-available/reaper
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;

    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL certificates (use Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable and reload:
```bash
sudo ln -s /etc/nginx/sites-available/reaper /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 9. SSL Certificate (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot certonly --standalone -d yourdomain.com
```

### 10. Test Connectivity

```bash
# Test API
curl https://yourdomain.com/api/health

# Test database
psql postgresql://reaper:password@localhost:5432/reaper_prod -c "SELECT 1"

# Test Redis
redis-cli -a password ping  # Should return PONG

# Test Qdrant
curl http://localhost:6333/health
```

## Monitoring & Logs

```bash
# View service logs
docker-compose logs postgres
docker-compose logs redis

# API logs
tail -f /var/log/reaper/reaper.log  # If configured

# Systemd service logs
journalctl -u reaper-api.service -f
journalctl -u reaper-worker.service -f
```

## Backup & Recovery

### Database Backup

```bash
# Full backup
pg_dump -h localhost -U reaper -d reaper_prod > backup_$(date +%Y%m%d).sql

# Restore
psql -h localhost -U reaper -d reaper_prod < backup_20260329.sql
```

### Docker Volume Backups

```bash
# Backup PostgreSQL data
docker run --rm -v reaper-server_postgres_data:/data -v $(pwd):/backup \
  busybox tar czf /backup/postgres_backup.tar.gz -C / data

# Backup Redis data
docker run --rm -v reaper-server_redis_data:/data -v $(pwd):/backup \
  busybox tar czf /backup/redis_backup.tar.gz -C / data
```

## Troubleshooting

**Port conflicts:**
```bash
# Check what's using port 5432
lsof -i :5432
```

**Database connection refused:**
```bash
# Verify PostgreSQL is running
docker-compose ps
docker-compose logs postgres

# Test connection
psql postgresql://reaper:password@localhost:5432/reaper_prod -c "SELECT 1"
```

**Celery tasks not processing:**
```bash
# Verify Redis connection
redis-cli ping

# Check Celery worker logs
docker-compose logs celery-worker
```

**Out of memory:**
```bash
# Check resource usage
docker stats

# Increase available memory or reduce log retention
```

## Production Checklist

- [ ] Environment variables secured (strong passwords)
- [ ] Database backups automated (daily)
- [ ] SSL certificate configured
- [ ] Firewall rules set (only 80, 443, SSH)
- [ ] Monitoring/alerts configured (Sentry)
- [ ] Log rotation configured
- [ ] Auto-restart on failure (systemd)
- [ ] Regular security updates scheduled
