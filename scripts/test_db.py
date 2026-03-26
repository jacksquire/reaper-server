#!/usr/bin/env python3
"""Test database connection."""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from reaper.core.database import test_connection, engine
from reaper.core.config import settings


def main():
    print("Testing database connection...")
    print(f"Database URL: {settings.database_url[:30]}...")

    if test_connection():
        print("✓ Database connection successful!")

        # Test table access
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✓ PostgreSQL version: {version}")

        return 0
    else:
        print("✗ Database connection failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
