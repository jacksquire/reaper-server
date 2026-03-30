#!/bin/bash
# The Reaper - Local Development Setup
# This script sets up your local development environment

set -e

echo "============================================"
echo "The Reaper - Development Setup"
echo "============================================"
echo ""

# Check Python version
echo "1️⃣  Checking Python version..."
python_version=$(python3 --version 2>&1)
if [[ $? -eq 0 ]]; then
    echo "✓ $python_version"
else
    echo "✗ Python 3 is not installed. Please install Python 3.11+"
    exit 1
fi

# Create virtual environment
echo ""
echo "2️⃣  Setting up virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo ""
echo "3️⃣  Installing dependencies..."
pip install -e ".[dev]" -q
echo "✓ Dependencies installed"

# Check PostgreSQL
echo ""
echo "4️⃣  Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    echo "✓ PostgreSQL is installed"

    # Try to create database
    echo ""
    echo "5️⃣  Setting up database..."

    # Create database if it doesn't exist
    psql -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = 'reaper_dev'" | grep -q 1
    if [ $? -ne 0 ]; then
        echo "  Creating database 'reaper_dev'..."
        psql -U postgres -c "CREATE DATABASE reaper_dev;" 2>/dev/null || echo "  (Database may already exist)"
    else
        echo "  Database 'reaper_dev' already exists"
    fi

    # Run migrations
    echo "  Running database migrations..."
    alembic upgrade head
    echo "✓ Database setup complete"

    # Test connection
    echo ""
    echo "6️⃣  Testing database connection..."
    python scripts/test_db.py

else
    echo "⚠️  PostgreSQL not found. Install with:"
    echo "   - macOS: brew install postgresql@16"
    echo "   - Linux: sudo apt-get install postgresql"
    echo ""
    echo "After installing PostgreSQL, re-run this script."
fi

# Copy env if needed
echo ""
echo "7️⃣  Checking environment configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ Created .env from .env.example"
    echo "⚠️  Edit .env and add your API keys:"
    echo "   - ANTHROPIC_API_KEY"
    echo "   - OPENAI_API_KEY"
    echo "   - Other data source credentials"
else
    echo "✓ .env file already exists"
fi

echo ""
echo "============================================"
echo "✅ Setup Complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Edit .env and add your API keys"
echo "2. Start the FastAPI server:"
echo "   uvicorn reaper.main:app --reload"
echo ""
echo "3. In another terminal, start Celery worker:"
echo "   celery -A reaper.core.celery_app worker --loglevel=info"
echo ""
echo "4. In another terminal, start Celery beat:"
echo "   celery -A reaper.core.celery_app beat --loglevel=info"
echo ""
echo "5. Visit http://localhost:8000/docs for API documentation"
echo ""
