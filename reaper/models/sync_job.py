"""SyncJob model - tracks ETL/sync operations."""

from datetime import datetime
from sqlalchemy import Column, String, ForeignKey, DateTime, JSON, Integer, Text
from reaper.core.database import Base
from uuid import uuid4

class SyncJob(Base):
    """Tracks data sync jobs (ETL operations)."""
    __tablename__ = "sync_jobs"
    
    id = Column(String(255), primary_key=True, default=lambda: str(uuid4()))
    client_id = Column(String(255), ForeignKey("clients.id"), nullable=False)
    data_source_id = Column(String(255), ForeignKey("data_sources.id"), nullable=False)
    
    # Job tracking
    job_type = Column(String(50), nullable=False)  # sync, transform, backfill
    status = Column(String(50), default="pending")  # pending, running, success, failed
    
    # Timing
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Metrics
    records_processed = Column(Integer, default=0)
    records_created = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    error_count = Column(Integer, default=0)
    
    # Sync state
    cursor = Column(String(500), nullable=True)  # Pagination cursor for incremental sync
    checkpoint = Column(JSON, nullable=True)  # Save state for resumable syncs
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<SyncJob {self.job_type} for {self.data_source_id} - {self.status}>"
