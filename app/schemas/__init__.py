"""
Schemas package for CrashSentinel.
"""

from .upload_schema import (
    UploadRequest, 
    UploadResponse, 
    DetectionResult, 
    LocationData,
    UploadMetadata,
    ErrorResponse
)
from .alert_schema import (
    AlertRequest,
    AlertResponse,
    CallInfo,
    CallStatusResponse,
    CallType,
    CallStatus
)
from .events_schema import (
    EventsFilter,
    EventsResponse,
    DetectionEvent,
    CallEvent,
    HealthResponse,
    EventType,
    CrashFilter,
    DateRangeFilter
)

__all__ = [
    "UploadRequest",
    "UploadResponse", 
    "DetectionResult",
    "LocationData",
    "UploadMetadata",
    "ErrorResponse",
    "AlertRequest",
    "AlertResponse",
    "CallInfo",
    "CallStatusResponse",
    "CallType",
    "CallStatus",
    "EventsFilter",
    "EventsResponse",
    "DetectionEvent",
    "CallEvent",
    "HealthResponse",
    "EventType",
    "CrashFilter",
    "DateRangeFilter"
]
