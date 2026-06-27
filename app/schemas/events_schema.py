"""
Pydantic schemas for events endpoint requests and responses.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """Types of events that can be queried."""
    DETECTION = "detection"
    CALL = "call"
    ALL = "all"


class CrashFilter(str, Enum):
    """Filter for crash detection status."""
    CRASH_ONLY = "true"
    NO_CRASH_ONLY = "false"
    ALL = "all"


class DateRangeFilter(BaseModel):
    """Date range filter for event queries."""
    start_date: Optional[datetime] = Field(None, description="Start date for filtering")
    end_date: Optional[datetime] = Field(None, description="End date for filtering")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        """Ensure end_date is after start_date."""
        if v and 'start_date' in values and values['start_date']:
            if v <= values['start_date']:
                raise ValueError('end_date must be after start_date')
        return v


class EventsFilter(BaseModel):
    """Filter parameters for events query."""
    event_type: EventType = Field(EventType.ALL, description="Type of events to return")
    date_range: Optional[DateRangeFilter] = Field(None, description="Date range filter")
    victim_name: Optional[str] = Field(None, max_length=100, description="Filter by victim name")
    crash_detected: Optional[CrashFilter] = Field(CrashFilter.ALL, description="Filter by crash detection status")
    location: Optional[str] = Field(None, max_length=255, description="Filter by location")
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of results")
    offset: int = Field(0, ge=0, description="Number of results to skip")


class DetectionEvent(BaseModel):
    """Detection event data."""
    id: int = Field(..., description="Detection ID")
    timestamp: datetime = Field(..., description="Detection timestamp")
    crash_detected: bool = Field(..., description="Whether crash was detected")
    confidence: float = Field(..., description="Confidence score")
    location: Optional[str] = Field(None, description="Location")
    victim_name: Optional[str] = Field(None, description="Victim name")
    processing_time_ms: Optional[int] = Field(None, description="Processing time")
    frame_count: Optional[int] = Field(None, description="Frames processed")


class CallEvent(BaseModel):
    """Call event data."""
    id: int = Field(..., description="Call ID")
    timestamp: datetime = Field(..., description="Call timestamp")
    call_type: str = Field(..., description="Call type (authority/guardian)")
    phone: str = Field(..., description="Phone number called")
    status: str = Field(..., description="Call status")
    location: Optional[str] = Field(None, description="Location")
    victim_name: Optional[str] = Field(None, description="Victim name")
    bland_call_id: Optional[str] = Field(None, description="Bland AI call ID")


class EventsResponse(BaseModel):
    """Response schema for events endpoint."""
    success: bool = Field(..., description="Query success status")
    total_count: int = Field(..., description="Total number of events matching filter")
    detections: List[DetectionEvent] = Field(default_factory=list, description="Detection events")
    calls: List[CallEvent] = Field(default_factory=list, description="Call events")
    filters_applied: EventsFilter = Field(..., description="Filters that were applied")
    message: str = Field(..., description="Response message")


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field("ok", description="Application health status")
    timestamp: datetime = Field(..., description="Health check timestamp")
    version: str = Field(..., description="Application version")
    database_status: str = Field(..., description="Database connection status")
