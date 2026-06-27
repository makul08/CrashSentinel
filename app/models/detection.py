"""
Detection model for storing crash detection results.
"""

from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from ..database import Base


class Detection(Base):
    """Model for storing crash detection events."""
    
    __tablename__ = "detections"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    confidence = Column(Float, nullable=False, index=True)
    crash_detected = Column(Boolean, nullable=False, index=True)
    location = Column(String(255), nullable=True, index=True)
    victim_name = Column(String(100), nullable=True, index=True)
    guardian_phone = Column(String(20), nullable=True)
    gps_latitude = Column(Float, nullable=True)
    gps_longitude = Column(Float, nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    frame_count = Column(Integer, nullable=True)
    metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    def __repr__(self):
        return f"<Detection(id={self.id}, crash_detected={self.crash_detected}, confidence={self.confidence})>"
