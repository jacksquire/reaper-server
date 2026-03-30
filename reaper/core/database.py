"""Database configuration and connection management."""

from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool
import os

# Get database URL from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/reaper_dev"
)

# Create engine with connection pooling
# Use NullPool for Railway (managed pools), QueuePool for local dev
pool_class = NullPool if os.getenv("ENVIRONMENT") == "production" else QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=pool_class,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    connect_args={"connect_timeout": 10}
)

# Declarative base for ORM models
Base = declarative_base()

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db() -> Generator[Session, None, None]:
    """Dependency injection for database sessions in FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database (create all tables)."""
    Base.metadata.create_all(bind=engine)

def test_connection():
    """Test database connection."""
    try:
        with engine.connect() as connection:
            result = connection.execute("SELECT 1")
            print(f"✅ Database connection successful: {DATABASE_URL}")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False
