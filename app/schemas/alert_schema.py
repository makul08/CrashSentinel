"""
Pydantic schemas for alert endpoint requests and responses.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum


class CallType(str, Enum):
    """Types of calls that can be triggered."""
    AUTHORITY = "authority"
    GUARDIAN = "guardian"


class CallStatus(str, Enum):
    """Status of call attempts."""
    INITIATED = "initiated"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING = "pending"


class AlertRequest(BaseModel):
    """Request schema for triggering emergency alerts."""
    authority_phone: str = Field(..., max_length=20, description="Authority phone number")
    guardian_phone: Optional[str] = Field(None, max_length=20, description="Guardian phone number")
    location: str = Field(..., description="Location of incident")
    victim_name: Optional[str] = Field(None, max_length=100, description="Victim's name")
    timestamp: datetime = Field(..., description="Incident timestamp")
    detection_id: int = Field(..., description="Related detection ID")
    
    @validator('authority_phone')
    def validate_phone(cls, v):
        """Basic phone number validation."""
        if not v.startswith('+'):
            raise ValueError('Phone number must start with + and country code')
        return v
    
    @validator('guardian_phone')
    def validate_guardian_phone(cls, v):
        """Basic guardian phone number validation."""
        if v and not v.startswith('+'):
            raise ValueError('Guardian phone number must start with + and country code')
        return v


class CallInfo(BaseModel):
    """Information about a triggered call."""
    call_type: CallType = Field(..., description="Type of call")
    phone: str = Field(..., description="Phone number called")
    status: CallStatus = Field(..., description="Call status")
    message: str = Field(..., description="Message sent")
    scheduled_for: Optional[datetime] = Field(None, description="When call is scheduled")


class AlertResponse(BaseModel):
    """Response schema for alert endpoint."""
    success: bool = Field(..., description="Alert triggering success status")
    status: str = Field(..., description="Overall alert status")
    message: str = Field(..., description="Response message")
    calls_triggered: list[CallInfo] = Field(..., description="List of triggered calls")
    authority_call_id: Optional[int] = Field(None, description="Database ID of authority call")
    guardian_call_id: Optional[int] = Field(None, description="Database ID of guardian call")


class CallStatusResponse(BaseModel):
    """Response for call status queries."""
    call_id: int = Field(..., description="Database call ID")
    bland_call_id: Optional[str] = Field(None, description="Bland AI call ID")
    status: CallStatus = Field(..., description="Current call status")
    call_type: CallType = Field(..., description="Type of call")
    phone: str = Field(..., description="Phone number")
    timestamp: datetime = Field(..., description="Call timestamp")
    error_message: Optional[str] = Field(None, description="Error message if failed")
