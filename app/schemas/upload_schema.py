"""
Pydantic schemas for upload endpoint requests and responses.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MediaType(str, Enum):
    """Supported media types for upload."""
    VIDEO = "video"
    IMAGES = "images"


class LocationData(BaseModel):
    """GPS location information."""
    latitude: float = Field(..., ge=-90, le=90, description="GPS latitude")
    longitude: float = Field(..., ge=-180, le=180, description="GPS longitude")
    address: Optional[str] = Field(None, description="Human-readable address")


class UploadMetadata(BaseModel):
    """Metadata for crash detection upload."""
    victim_name: Optional[str] = Field(None, max_length=100, description="Victim's name")
    guardian_phone: Optional[str] = Field(None, max_length=20, description="Guardian's phone number")
    location: Optional[LocationData] = Field(None, description="GPS location data")
    timestamp: Optional[datetime] = Field(None, description="Event timestamp")
    description: Optional[str] = Field(None, max_length=500, description="Additional description")


class UploadRequest(BaseModel):
    """Request schema for file upload endpoint."""
    media_type: MediaType = Field(..., description="Type of media being uploaded")
    metadata: Optional[UploadMetadata] = Field(None, description="Optional metadata")


class DetectionResult(BaseModel):
    """Result of crash detection analysis."""
    crash_detected: bool = Field(..., description="Whether crash was detected")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence score")
    timestamp: datetime = Field(..., description="Detection timestamp")
    location: Optional[str] = Field(None, description="Detection location")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    frame_count: Optional[int] = Field(None, description="Number of frames processed")
    
    @validator('confidence')
    def validate_confidence(cls, v):
        """Ensure confidence is a valid percentage."""
        return round(v, 3)


class UploadResponse(BaseModel):
    """Response schema for upload endpoint."""
    success: bool = Field(..., description="Upload success status")
    detection: DetectionResult = Field(..., description="Detection results")
    detection_id: int = Field(..., description="Database ID of detection record")
    message: str = Field(..., description="Response message")


class ErrorResponse(BaseModel):
    """Standard error response schema."""
    error: bool = Field(True, description="Error indicator")
    message: str = Field(..., description="Error message")
    details: Optional[str] = Field(None, description="Additional error details")
