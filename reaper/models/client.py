"""Client model - represents a client/account in the system."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, Boolean
from reaper.core.database import Base
from uuid import uuid4

class Client(Base):
    """Client profile and configuration."""
    __tablename__ = "clients"
    
    id = Column(String(255), primary_key=True, default=lambda: str(uuid4()))
    name = Column(String(255), unique=True, nullable=False)
    industry = Column(String(255), nullable=True)
    monthly_revenue = Column(Integer, nullable=True)  # In dollars
    
    # Strategic configuration
    risk_tolerance = Column(String(50), default="medium")  # low, medium, high
    strategic_goals = Column(JSON, default=[])  # List of top 3 goals
    
    # Contact info
    email = Column(String(255), nullable=True)
    webhook_url = Column(String(500), nullable=True)  # For approval callbacks
    
    # Status
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Client {self.name} (id={self.id})>"
