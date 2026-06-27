"""
Call model for storing Bland AI call logs.
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func
from ..database import Base


class Call(Base):
    """Model for storing call events and their status."""
    
    __tablename__ = "calls"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    call_type = Column(String(20), nullable=False, index=True)  # 'authority' or 'guardian'
    phone = Column(String(20), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)  # 'initiated', 'completed', 'failed'
    message = Column(Text, nullable=False)
    location = Column(String(255), nullable=True)
    victim_name = Column(String(100), nullable=True)
    bland_call_id = Column(String(100), nullable=True, unique=True)  # Bland AI call identifier
    response_data = Column(Text, nullable=True)  # JSON string for Bland AI response
    error_message = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<Call(id={self.id}, type={self.call_type}, status={self.status}, phone={self.phone})>"
