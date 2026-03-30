"""DataSource model - external data source configuration."""

from datetime import datetime
from sqlalchemy import Column, String, ForeignKey, DateTime, JSON, Boolean, Integer
from reaper.core.database import Base
from uuid import uuid4

class DataSource(Base):
    """Data source configuration for a client (YouTube, GA4, Attio, etc)."""
    __tablename__ = "data_sources"
    
    id = Column(String(255), primary_key=True, default=lambda: str(uuid4()))
    client_id = Column(String(255), ForeignKey("clients.id"), nullable=False)
    
    source_type = Column(String(50), nullable=False)  # youtube, ga4, attio, gsc, dataforseo, wordpress
    name = Column(String(255), nullable=False)  # "Heavy Duty Leads YouTube"
    
    # OAuth/API credentials (encrypted)
    credentials = Column(JSON, nullable=True)  # {access_token, refresh_token, scope, expires_at}
    api_key = Column(String(500), nullable=True)  # For API key-based sources
    
    # Sync configuration
    sync_enabled = Column(Boolean, default=True)
    sync_frequency = Column(String(50), default="daily")  # hourly, daily, weekly
    last_synced_at = Column(DateTime, nullable=True)
    last_sync_error = Column(String(500), nullable=True)
    
    # Source-specific config
    config = Column(JSON, default={})  # GA4 property_id, YouTube channel_id, etc.
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<DataSource {self.source_type} for client {self.client_id}>"
