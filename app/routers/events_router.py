"""
Events router for querying detection and call history.
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from ..database import get_db
from ..models import Detection, Call
from ..schemas.events_schema import (
    EventsFilter,
    EventsResponse,
    DetectionEvent,
    CallEvent,
    HealthResponse,
    EventType,
    CrashFilter,
    DateRangeFilter
)
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/events", tags=["events"])


@router.get("/", response_model=EventsResponse)
async def get_events(
    event_type: EventType = Query(EventType.ALL, description="Type of events to return"),
    start_date: Optional[datetime] = Query(None, description="Start date for filtering (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering (ISO format)"),
    victim_name: Optional[str] = Query(None, description="Filter by victim name"),
    crash_detected: Optional[CrashFilter] = Query(CrashFilter.ALL, description="Filter by crash detection status"),
    location: Optional[str] = Query(None, description="Filter by location"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db)
):
    """
    Query detection and call history with various filters.
    
    Supports filtering by:
    - Event type (detection, call, or all)
    - Date range
    - Victim name
    - Crash detection status
    - Location
    - Pagination
    """
    try:
        # Build date range filter
        date_range = None
        if start_date or end_date:
            date_range = DateRangeFilter(
                start_date=start_date,
                end_date=end_date
            )
        
        # Create filter object
        events_filter = EventsFilter(
            event_type=event_type,
            date_range=date_range,
            victim_name=victim_name,
            crash_detected=crash_detected,
            location=location,
            limit=limit,
            offset=offset
        )
        
        # Query detections
        detections = []
        total_detections = 0
        
        if event_type in [EventType.ALL, EventType.DETECTION]:
            detection_query = db.query(Detection)
            
            # Apply filters
            if date_range:
                if date_range.start_date:
                    detection_query = detection_query.filter(Detection.timestamp >= date_range.start_date)
                if date_range.end_date:
                    detection_query = detection_query.filter(Detection.timestamp <= date_range.end_date)
            
            if victim_name:
                detection_query = detection_query.filter(Detection.victim_name.ilike(f"%{victim_name}%"))
            
            if crash_detected != CrashFilter.ALL:
                crash_bool = crash_detected == CrashFilter.CRASH_ONLY
                detection_query = detection_query.filter(Detection.crash_detected == crash_bool)
            
            if location:
                detection_query = detection_query.filter(Detection.location.ilike(f"%{location}%"))
            
            # Get total count
            total_detections = detection_query.count()
            
            # Apply pagination and ordering
            detection_results = detection_query.order_by(desc(Detection.timestamp)).offset(offset).limit(limit).all()
            
            # Convert to response format
            for detection in detection_results:
                detections.append(DetectionEvent(
                    id=detection.id,
                    timestamp=detection.timestamp,
                    crash_detected=detection.crash_detected,
                    confidence=detection.confidence,
                    location=detection.location,
                    victim_name=detection.victim_name,
                    processing_time_ms=detection.processing_time_ms,
                    frame_count=detection.frame_count
                ))
        
        # Query calls
        calls = []
        total_calls = 0
        
        if event_type in [EventType.ALL, EventType.CALL]:
            call_query = db.query(Call)
            
            # Apply filters
            if date_range:
                if date_range.start_date:
                    call_query = call_query.filter(Call.timestamp >= date_range.start_date)
                if date_range.end_date:
                    call_query = call_query.filter(Call.timestamp <= date_range.end_date)
            
            if victim_name:
                call_query = call_query.filter(Call.victim_name.ilike(f"%{victim_name}%"))
            
            if location:
                call_query = call_query.filter(Call.location.ilike(f"%{location}%"))
            
            # Get total count
            total_calls = call_query.count()
            
            # Apply pagination and ordering
            call_results = call_query.order_by(desc(Call.timestamp)).offset(offset).limit(limit).all()
            
            # Convert to response format
            for call in call_results:
                calls.append(CallEvent(
                    id=call.id,
                    timestamp=call.timestamp,
                    call_type=call.call_type,
                    phone=call.phone,
                    status=call.status,
                    location=call.location,
                    victim_name=call.victim_name,
                    bland_call_id=call.bland_call_id
                ))
        
        # Calculate total count
        total_count = total_detections + total_calls
        
        # Create response message
        message_parts = []
        if event_type == EventType.ALL:
            message_parts.append(f"Found {total_detections} detections and {total_calls} calls")
        elif event_type == EventType.DETECTION:
            message_parts.append(f"Found {total_detections} detections")
        elif event_type == EventType.CALL:
            message_parts.append(f"Found {total_calls} calls")
        
        if any([victim_name, location, date_range, crash_detected != CrashFilter.ALL]):
            message_parts.append("with applied filters")
        
        message = " ".join(message_parts)
        
        return EventsResponse(
            success=True,
            total_count=total_count,
            detections=detections,
            calls=calls,
            filters_applied=events_filter,
            message=message
        )
        
    except Exception as e:
        logger.error(f"Error querying events: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to query events: {str(e)}")


@router.get("/detections")
async def get_detections(
    crash_detected: Optional[bool] = Query(None, description="Filter by crash detection status"),
    victim_name: Optional[str] = Query(None, description="Filter by victim name"),
    location: Optional[str] = Query(None, description="Filter by location"),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum confidence score"),
    start_date: Optional[datetime] = Query(None, description="Start date for filtering"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db)
):
    """
    Get detection events with detailed filtering options.
    """
    try:
        query = db.query(Detection)
        
        # Apply filters
        if crash_detected is not None:
            query = query.filter(Detection.crash_detected == crash_detected)
        
        if victim_name:
            query = query.filter(Detection.victim_name.ilike(f"%{victim_name}%"))
        
        if location:
            query = query.filter(Detection.location.ilike(f"%{location}%"))
        
        if min_confidence is not None:
            query = query.filter(Detection.confidence >= min_confidence)
        
        if start_date:
            query = query.filter(Detection.timestamp >= start_date)
        
        if end_date:
            query = query.filter(Detection.timestamp <= end_date)
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination and ordering
        detections = query.order_by(desc(Detection.timestamp)).offset(offset).limit(limit).all()
        
        # Format results
        detection_list = []
        for detection in detections:
            detection_list.append({
                "id": detection.id,
                "timestamp": detection.timestamp,
                "crash_detected": detection.crash_detected,
                "confidence": detection.confidence,
                "location": detection.location,
                "victim_name": detection.victim_name,
                "guardian_phone": detection.guardian_phone,
                "gps_latitude": detection.gps_latitude,
                "gps_longitude": detection.gps_longitude,
                "processing_time_ms": detection.processing_time_ms,
                "frame_count": detection.frame_count,
                "metadata": detection.metadata
            })
        
        return {
            "success": True,
            "total_count": total_count,
            "detections": detection_list,
            "filters": {
                "crash_detected": crash_detected,
                "victim_name": victim_name,
                "location": location,
                "min_confidence": min_confidence,
                "start_date": start_date,
                "end_date": end_date,
                "limit": limit,
                "offset": offset
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting detections: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get detections: {str(e)}")


@router.get("/detection/{detection_id}")
async def get_detection_details(detection_id: int, db: Session = Depends(get_db)):
    """
    Get detailed information about a specific detection.
    """
    try:
        detection = db.query(Detection).filter(Detection.id == detection_id).first()
        if not detection:
            raise HTTPException(status_code=404, detail=f"Detection {detection_id} not found")
        
        # Get related calls
        related_calls = db.query(Call).filter(
            Call.location == detection.location,
            Call.timestamp >= detection.timestamp,
            Call.timestamp <= detection.timestamp.replace(second=detection.timestamp.second + 300)  # Within 5 minutes
        ).all()
        
        # Format calls
        calls_list = []
        for call in related_calls:
            calls_list.append({
                "id": call.id,
                "timestamp": call.timestamp,
                "call_type": call.call_type,
                "phone": call.phone,
                "status": call.status,
                "message": call.message,
                "bland_call_id": call.bland_call_id,
                "error_message": call.error_message
            })
        
        return {
            "success": True,
            "detection": {
                "id": detection.id,
                "timestamp": detection.timestamp,
                "crash_detected": detection.crash_detected,
                "confidence": detection.confidence,
                "location": detection.location,
                "victim_name": detection.victim_name,
                "guardian_phone": detection.guardian_phone,
                "gps_latitude": detection.gps_latitude,
                "gps_longitude": detection.gps_longitude,
                "processing_time_ms": detection.processing_time_ms,
                "frame_count": detection.frame_count,
                "metadata": detection.metadata
            },
            "related_calls": calls_list
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting detection details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get detection details: {str(e)}")


@router.get("/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """
    Get system statistics and summary information.
    """
    try:
        # Detection statistics
        total_detections = db.query(Detection).count()
        crash_detections = db.query(Detection).filter(Detection.crash_detected == True).count()
        
        # Calculate average confidence
        avg_confidence = db.query(Detection.confidence).filter(Detection.crash_detected == True).all()
        avg_confidence_value = sum(conf[0] for conf in avg_confidence) / len(avg_confidence) if avg_confidence else 0
        
        # Call statistics
        total_calls = db.query(Call).count()
        authority_calls = db.query(Call).filter(Call.call_type == "authority").count()
        guardian_calls = db.query(Call).filter(Call.call_type == "guardian").count()
        
        # Call status breakdown
        completed_calls = db.query(Call).filter(Call.status == "completed").count()
        failed_calls = db.query(Call).filter(Call.status == "failed").count()
        initiated_calls = db.query(Call).filter(Call.status == "initiated").count()
        
        # Recent activity (last 24 hours)
        from datetime import timedelta
        yesterday = datetime.now() - timedelta(days=1)
        
        recent_detections = db.query(Detection).filter(Detection.timestamp >= yesterday).count()
        recent_calls = db.query(Call).filter(Call.timestamp >= yesterday).count()
        
        return {
            "success": True,
            "statistics": {
                "detections": {
                    "total": total_detections,
                    "crash_detected": crash_detections,
                    "no_crash": total_detections - crash_detections,
                    "crash_rate": round((crash_detections / total_detections * 100), 2) if total_detections > 0 else 0,
                    "average_confidence": round(avg_confidence_value, 3),
                    "recent_24h": recent_detections
                },
                "calls": {
                    "total": total_calls,
                    "authority_calls": authority_calls,
                    "guardian_calls": guardian_calls,
                    "completed": completed_calls,
                    "failed": failed_calls,
                    "initiated": initiated_calls,
                    "recent_24h": recent_calls
                }
            },
            "generated_at": datetime.now()
        }
        
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@router.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint with database connectivity test.
    """
    try:
        # Test database connection
        db.execute("SELECT 1")
        database_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        database_status = "disconnected"
    
    return HealthResponse(
        status="ok" if database_status == "connected" else "error",
        timestamp=datetime.now(),
        version=settings.app_version,
        database_status=database_status
    )


@router.get("/")
async def root_health():
    """Root health check endpoint."""
    return {"status": "ok", "service": "CrashSentinel Events API"}
