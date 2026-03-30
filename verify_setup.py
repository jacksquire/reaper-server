#!/usr/bin/env python3
"""
The Reaper - Setup Verification Script

Run this after setup to verify everything is configured correctly:
    python verify_setup.py

This script checks:
- Python version and dependencies
- Database connectivity
- Environment variables
- Agent imports
- Integration stubs
- Test suite readiness
"""

import sys
import subprocess
from pathlib import Path


def print_header(text):
    """Print a formatted header."""
    print(f"\n{'=' * 60}")
    print(f"  {text}")
    print(f"{'=' * 60}")


def print_check(name, passed, details=""):
    """Print a check result."""
    status = "✅ PASS" if passed else "❌ FAIL"
    message = f"{name:<40} {status}"
    if details:
        message += f"  ({details})"
    print(message)
    return passed


def check_python_version():
    """Check Python version is 3.11+."""
    version = sys.version_info
    passed = version.major == 3 and version.minor >= 11
    details = f"{version.major}.{version.minor}.{version.micro}"
    return print_check("Python Version", passed, details)


def check_dependencies():
    """Check core dependencies are installed."""
    dependencies = [
        "fastapi",
        "sqlalchemy",
        "celery",
        "redis",
        "anthropic",
        "pytest",
        "pydantic",
    ]

    all_passed = True
    for dep in dependencies:
        try:
            __import__(dep)
            print_check(f"  → {dep}", True)
        except ImportError:
            print_check(f"  → {dep}", False)
            all_passed = False

    return all_passed


def check_database_url():
    """Check DATABASE_URL is set."""
    import os
    db_url = os.getenv("DATABASE_URL")
    passed = bool(db_url)
    details = db_url[:50] + "..." if db_url and len(db_url) > 50 else db_url or "Not set"
    return print_check("DATABASE_URL", passed, details)


def check_anthropic_api_key():
    """Check ANTHROPIC_API_KEY is set."""
    import os
    key = os.getenv("ANTHROPIC_API_KEY")
    passed = bool(key)
    details = key[:10] + "..." if key else "Not set"
    return print_check("ANTHROPIC_API_KEY", passed, details)


def check_agent_imports():
    """Check all agents can be imported."""
    agents = [
        ("ReaperOrchestrator", "reaper.agents.orchestrator"),
        ("GrowthEngine", "reaper.agents.growth_engine"),
        ("ContentEngine", "reaper.agents.content_engine"),
        ("MarketingStrategist", "reaper.agents.marketing_strategist"),
    ]

    all_passed = True
    for name, module in agents:
        try:
            exec(f"from {module} import {name}")
            print_check(f"  → {name}", True)
        except Exception as e:
            print_check(f"  → {name}", False, str(e)[:30])
            all_passed = False

    return all_passed


def check_integration_stubs():
    """Check integration stubs exist."""
    integrations = [
        "reaper.integrations.youtube",
        "reaper.integrations.ga4",
        "reaper.integrations.attio_crm",
    ]

    all_passed = True
    for module in integrations:
        try:
            __import__(module)
            name = module.split(".")[-1]
            print_check(f"  → {name}", True)
        except Exception as e:
            print_check(f"  → {module}", False, str(e)[:30])
            all_passed = False

    return all_passed


def check_test_files():
    """Check test files exist."""
    test_files = [
        "tests/test_agents.py",
        "tests/test_api.py",
        "tests/test_integrations.py",
        "tests/test_workers.py",
        "tests/conftest.py",
    ]

    all_passed = True
    for file in test_files:
        path = Path(file)
        name = path.name
        if path.exists():
            lines = len(path.read_text().splitlines())
            print_check(f"  → {name}", True, f"{lines} lines")
        else:
            print_check(f"  → {name}", False, "File not found")
            all_passed = False

    return all_passed


def check_database_connection():
    """Check database connection."""
    try:
        from sqlalchemy import create_engine, text
        import os

        db_url = os.getenv("DATABASE_URL", "sqlite:///:memory:")
        engine = create_engine(db_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return print_check("Database Connection", True, "Connected")
    except Exception as e:
        return print_check("Database Connection", False, str(e)[:40])


def check_file_structure():
    """Check project file structure."""
    directories = [
        "reaper",
        "reaper/agents",
        "reaper/api",
        "reaper/integrations",
        "reaper/models",
        "reaper/workers",
        "reaper/core",
        "tests",
        "alembic",
    ]

    all_passed = True
    for directory in directories:
        path = Path(directory)
        if path.exists():
            count = len(list(path.glob("*.py")))
            print_check(f"  → {directory}", True, f"{count} .py files")
        else:
            print_check(f"  → {directory}", False, "Directory not found")
            all_passed = False

    return all_passed


def check_configuration_files():
    """Check configuration files exist."""
    files = [
        "pyproject.toml",
        ".env",
        "alembic.ini",
        "reaper/main.py",
    ]

    all_passed = True
    for file in files:
        path = Path(file)
        if path.exists():
            print_check(f"  → {file}", True)
        else:
            print_check(f"  → {file}", False, "File not found")
            all_passed = False

    return all_passed


def main():
    """Run all verification checks."""
    print_header("The Reaper - Setup Verification")

    checks = [
        ("System Configuration", [
            check_python_version,
            check_file_structure,
            check_configuration_files,
        ]),
        ("Dependencies", [
            check_dependencies,
        ]),
        ("Environment Variables", [
            check_database_url,
            check_anthropic_api_key,
        ]),
        ("Agent Imports", [
            check_agent_imports,
        ]),
        ("Integration Stubs", [
            check_integration_stubs,
        ]),
        ("Test Suite", [
            check_test_files,
        ]),
        ("Database", [
            check_database_connection,
        ]),
    ]

    results = {}
    for section_name, section_checks in checks:
        print_header(section_name)
        for check_func in section_checks:
            results[check_func.__name__] = check_func()

    # Summary
    print_header("Summary")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    print(f"\nResults: {passed}/{total} checks passed")

    if passed == total:
        print("\n✅ All checks passed! Your setup is ready.")
        print("\nNext steps:")
        print("  1. Start FastAPI: uvicorn reaper.main:app --reload")
        print("  2. Start Celery: celery -A reaper.core.celery_app worker --loglevel=info")
        print("  3. Visit: http://localhost:8000/docs")
        return 0
    else:
        print(f"\n⚠️  {total - passed} check(s) failed.")
        print("\nSee IMMEDIATE_NEXT_STEPS.md for setup instructions.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
