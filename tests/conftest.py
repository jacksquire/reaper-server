"""Pytest configuration and fixtures."""

import os
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from reaper.core.config import settings
from reaper.core.database import Base
from reaper.models import Client, DataSource


@pytest.fixture(scope="session")
def test_db_url():
    """Return test database URL."""
    return "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine(test_db_url):
    """Create test database engine."""
    engine = create_engine(
        test_db_url,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db_session(engine):
    """Create a new database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def test_client(db_session: Session):
    """Create a test client."""
    client = Client(
        id="test-client-1",
        name="Test Client",
        industry="Technology",
        monthly_revenue=50000,
        is_active=True,
        strategic_goals=["Increase demo bookings", "Lower CAC", "Improve qualification rate"],
    )
    db_session.add(client)
    db_session.commit()
    return client


@pytest.fixture
def test_data_source(db_session: Session, test_client: Client):
    """Create a test data source."""
    source = DataSource(
        client_id=test_client.id,
        source_type="youtube",
        source_name="Heavy Duty Leads YouTube",
        external_id="UCxxxxxx",
        is_enabled=True,
        config={
            "channel_id": "UCxxxxxx",
        },
    )
    db_session.add(source)
    db_session.commit()
    return source


@pytest.fixture
def mock_anthropic_response():
    """Mock Anthropic API response."""
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": '{"analysis_summary": "Test summary", "hypotheses": []}',
            }
        ],
        "model": "claude-opus-4-5-20251101",
        "stop_reason": "end_turn",
        "usage": {
            "input_tokens": 100,
            "output_tokens": 50,
        },
    }
