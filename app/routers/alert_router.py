"""
Alert router for handling emergency alert triggering and call management.
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Detection, Call
from ..schemas.alert_schema import (
    AlertRequest,
    AlertResponse,
    CallInfo,
    CallStatusResponse,
    CallType,
    CallStatus
)
from ..services.bland_service import bland_service
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/alert", tags=["alert"])


@router.post("/trigger-alert", response_model=AlertResponse)
async def trigger_alert(
    alert_request: AlertRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Trigger emergency alerts for a detected crash.
    
    This endpoint is typically called internally after crash detection,
    but can also be called manually for testing or manual alerts.
    
    Immediately places a call to authorities and schedules a guardian call after 60 seconds.
    """
    try:
        # Validate detection exists
        detection = db.query(Detection).filter(Detection.id == alert_request.detection_id).first()
        if not detection:
            raise HTTPException(status_code=404, detail=f"Detection {alert_request.detection_id} not found")
        
        logger.info(f"Triggering alerts for detection {alert_request.detection_id}")
        
        # Trigger emergency alerts via Bland service
        alert_results = await bland_service.trigger_emergency_alerts(
            authority_phone=alert_request.authority_phone,
            guardian_phone=alert_request.guardian_phone,
            location=alert_request.location,
            victim_name=alert_request.victim_name,
            timestamp=alert_request.timestamp
        )
        
        # Store call records in database
        call_records = []
        calls_triggered = []
        
        # Process authority call
        if alert_results["authority_call"]:
            authority_call = alert_results["authority_call"]
            
            # Create database record
            call_record = Call(
                timestamp=datetime.now(),
                call_type="authority",
                phone=alert_request.authority_phone,
                status=authority_call.get("status", "failed"),
                message=authority_call.get("message", ""),
                location=alert_request.location,
                victim_name=alert_request.victim_name,
                bland_call_id=authority_call.get("call_id"),
                response_data=str(authority_call.get("response", {})),
                error_message=authority_call.get("error") if not authority_call.get("success") else None
            )
            
            db.add(call_record)
            db.commit()
            db.refresh(call_record)
            call_records.append(call_record)
            
            # Add to response
            calls_triggered.append(CallInfo(
                call_type=CallType.AUTHORITY,
                phone=alert_request.authority_phone,
                status=CallStatus.INITIATED if authority_call.get("success") else CallStatus.FAILED,
                message=authority_call.get("message", ""),
                scheduled_for=None
            ))
        
        # Process guardian call
        if alert_results["guardian_call"] and alert_request.guardian_phone:
            guardian_call = alert_results["guardian_call"]
            
            # Create database record (may be scheduled)
            call_record = Call(
                timestamp=datetime.now(),
                call_type="guardian",
                phone=alert_request.guardian_phone,
                status=guardian_call.get("status", "failed"),
                message=guardian_call.get("message", ""),
                location=alert_request.location,
                victim_name=alert_request.victim_name,
                bland_call_id=guardian_call.get("call_id"),
                response_data=str(guardian_call.get("response", {})),
                error_message=guardian_call.get("error") if not guardian_call.get("success") else None
            )
            
            db.add(call_record)
            db.commit()
            db.refresh(call_record)
            call_records.append(call_record)
            
            # Add to response
            scheduled_for = None
            if guardian_call.get("status") == "scheduled":
                scheduled_for = guardian_call.get("scheduled_for")
            
            calls_triggered.append(CallInfo(
                call_type=CallType.GUARDIAN,
                phone=alert_request.guardian_phone,
                status=CallStatus.PENDING if guardian_call.get("status") == "scheduled" else 
                      CallStatus.INITIATED if guardian_call.get("success") else CallStatus.FAILED,
                message=guardian_call.get("message", ""),
                scheduled_for=scheduled_for
            ))
        
        # Prepare response
        success = alert_results["success"] and len(alert_results["errors"]) == 0
        status = "alerts_triggered" if success else "partial_failure"
        message = "Emergency alerts triggered successfully" if success else f"Alerts triggered with errors: {', '.join(alert_results['errors'])}"
        
        # Get call IDs for response
        authority_call_id = None
        guardian_call_id = None
        
        for call_record in call_records:
            if call_record.call_type == "authority":
                authority_call_id = call_record.id
            elif call_record.call_type == "guardian":
                guardian_call_id = call_record.id
        
        return AlertResponse(
            success=success,
            status=status,
            message=message,
            calls_triggered=calls_triggered,
            authority_call_id=authority_call_id,
            guardian_call_id=guardian_call_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to trigger alerts: {str(e)}")


@router.get("/call/{call_id}/status", response_model=CallStatusResponse)
async def get_call_status(call_id: int, db: Session = Depends(get_db)):
    """
    Get the status of a specific call.
    
    Returns both the database status and the latest status from Bland AI if available.
    """
    try:
        # Get call record from database
        call_record = db.query(Call).filter(Call.id == call_id).first()
        if not call_record:
            raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
        
        # Try to get latest status from Bland AI if we have a call ID
        bland_status = None
        if call_record.bland_call_id:
            try:
                bland_result = await bland_service.get_call_status(call_record.bland_call_id)
                if bland_result["success"]:
                    # Update database with latest status
                    call_record.status = bland_result["status"]
                    db.commit()
                    
                    bland_status = bland_result
            except Exception as e:
                logger.warning(f"Failed to get status from Bland AI for call {call_id}: {str(e)}")
        
        # Convert status string to enum
        try:
            status_enum = CallStatus(call_record.status.lower())
        except ValueError:
            status_enum = CallStatus.FAILED
        
        try:
            call_type_enum = CallType(call_record.call_type.lower())
        except ValueError:
            call_type_enum = CallType.AUTHORITY
        
        return CallStatusResponse(
            call_id=call_record.id,
            bland_call_id=call_record.bland_call_id,
            status=status_enum,
            call_type=call_type_enum,
            phone=call_record.phone,
            timestamp=call_record.timestamp,
            error_message=call_record.error_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting call status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get call status: {str(e)}")


@router.get("/calls")
async def list_calls(
    detection_id: Optional[int] = None,
    call_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    List calls with optional filtering.
    
    Query parameters:
    - detection_id: Filter by detection ID
    - call_type: Filter by call type ('authority' or 'guardian')
    - status: Filter by call status
    - limit: Maximum number of results (default: 100)
    - offset: Number of results to skip (default: 0)
    """
    try:
        # Build query
        query = db.query(Call)
        
        # Apply filters
        if detection_id:
            query = query.filter(Call.detection_id == detection_id)
        
        if call_type:
            query = query.filter(Call.call_type == call_type.lower())
        
        if status:
            query = query.filter(Call.status == status.lower())
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        calls = query.offset(offset).limit(limit).all()
        
        # Format results
        call_list = []
        for call in calls:
            call_list.append({
                "id": call.id,
                "timestamp": call.timestamp,
                "call_type": call.call_type,
                "phone": call.phone,
                "status": call.status,
                "location": call.location,
                "victim_name": call.victim_name,
                "bland_call_id": call.bland_call_id,
                "error_message": call.error_message
            })
        
        return {
            "success": True,
            "total_count": total_count,
            "calls": call_list,
            "filters": {
                "detection_id": detection_id,
                "call_type": call_type,
                "status": status,
                "limit": limit,
                "offset": offset
            }
        }
        
    except Exception as e:
        logger.error(f"Error listing calls: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list calls: {str(e)}")


@router.post("/test-call")
async def test_call(
    phone: str,
    call_type: str = "authority",
    test_message: str = "This is a test call from CrashSentinel emergency system."
):
    """
    Test endpoint for making a test call.
    
    This endpoint allows testing the Bland AI integration without triggering a full alert sequence.
    
    Query parameters:
    - phone: Phone number to call (with country code)
    - call_type: Type of test call ('authority' or 'guardian')
    - test_message: Custom message to deliver
    """
    try:
        if not phone.startswith('+'):
            raise HTTPException(status_code=400, detail="Phone number must start with + and country code")
        
        if call_type not in ["authority", "guardian"]:
            raise HTTPException(status_code=400, detail="call_type must be 'authority' or 'guardian'")
        
        logger.info(f"Making test call to {phone} with type {call_type}")
        
        # Make test call via Bland service
        result = await bland_service.make_call(
            phone=phone,
            message=test_message,
            call_type=f"test_{call_type}"
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Test call initiated successfully",
                "call_id": result["call_id"],
                "phone": phone,
                "call_type": call_type,
                "status": "initiated"
            }
        else:
            return {
                "success": False,
                "message": "Test call failed",
                "error": result.get("error", "Unknown error"),
                "phone": phone,
                "call_type": call_type,
                "status": "failed"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error making test call: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Test call failed: {str(e)}")


@router.get("/health")
async def alert_health():
    """Health check for alert endpoint."""
    return {"status": "ok", "endpoint": "alert"}
