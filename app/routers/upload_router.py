"""
Upload router for handling video and image uploads for crash detection.
"""

import logging
import time
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Detection
from ..schemas.upload_schema import (
    UploadRequest, 
    UploadResponse, 
    DetectionResult, 
    LocationData,
    UploadMetadata,
    ErrorResponse
)
from ..services.gemini_service import gemini_service
from ..services.bland_service import bland_service
from ..utils.video_processing import video_processor
from ..utils import speak  # Import the TTS function
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/upload", tags=["upload"])


async def parse_upload_metadata(
    media_type: str = Form(...),
    victim_name: Optional[str] = Form(None),
    guardian_phone: Optional[str] = Form(None),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    address: Optional[str] = Form(None),
    timestamp: Optional[str] = Form(None),
    description: Optional[str] = Form(None)
) -> UploadRequest:
    """
    Parse form data into UploadRequest object.
    """
    try:
        # Parse location data
        location = None
        if latitude is not None and longitude is not None:
            location = LocationData(
                latitude=latitude,
                longitude=longitude,
                address=address
            )
        
        # Parse timestamp
        parsed_timestamp = None
        if timestamp:
            try:
                parsed_timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            except ValueError:
                logger.warning(f"Invalid timestamp format: {timestamp}")
        
        # Create metadata
        metadata = None
        if any([victim_name, guardian_phone, location, parsed_timestamp, description]):
            metadata = UploadMetadata(
                victim_name=victim_name,
                guardian_phone=guardian_phone,
                location=location,
                timestamp=parsed_timestamp,
                description=description
            )
        
        return UploadRequest(
            media_type=media_type,
            metadata=metadata
        )
        
    except Exception as e:
        logger.error(f"Error parsing upload metadata: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid metadata: {str(e)}")


@router.post("/", response_model=UploadResponse)
async def upload_for_detection(
    background_tasks: BackgroundTasks,
    media_files: List[UploadFile] = File(...),
    upload_data: UploadRequest = Depends(parse_upload_metadata),
    db: Session = Depends(get_db)
):
    """
    Upload video or images for crash detection.
    
    Accepts either:
    - Single video file
    - Multiple image files
    
    Returns detection results and stores them in the database.
    """
    start_time = time.time()
    
    try:
        # Validate uploaded files
        if not media_files:
            raise HTTPException(status_code=400, detail="No files uploaded")
        
        # Process based on media type
        if upload_data.media_type == "video":
            if len(media_files) != 1:
                raise HTTPException(status_code=400, detail="Video upload requires exactly 1 file")
            
            result = await process_video_upload(
                media_files[0], 
                upload_data.metadata, 
                db, 
                start_time,
                background_tasks
            )
        elif upload_data.media_type == "images":
            if len(media_files) < 1:
                raise HTTPException(status_code=400, detail="Image upload requires at least 1 file")
            
            result = await process_image_upload(
                media_files, 
                upload_data.metadata, 
                db, 
                start_time,
                background_tasks
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported media type: {upload_data.media_type}")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in upload endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


async def process_video_upload(
    video_file: UploadFile,
    metadata: Optional[UploadMetadata],
    db: Session,
    start_time: float,
    background_tasks: BackgroundTasks
) -> UploadResponse:
    """
    Process single video file for crash detection.
    """
    try:
        # Validate file type
        if not video_file.content_type or not video_file.content_type.startswith('video/'):
            raise HTTPException(status_code=400, detail="Invalid video file type")
        
        # Read video file
        video_bytes = await video_file.read()
        
        # Validate video
        if not video_processor.validate_video_file(video_bytes):
            raise HTTPException(status_code=400, detail="Invalid or corrupted video file")
        
        # Get video info
        video_info = video_processor.get_video_info(video_bytes)
        logger.info(f"Processing video: {video_info}")
        
        # Extract frames
        frames = video_processor.extract_frames_from_video(video_bytes)
        
        if not frames:
            raise HTTPException(status_code=400, detail="No frames could be extracted from video")
        
        # Analyze frames with Gemini
        analysis_result = await gemini_service.analyze_multiple_frames(frames)
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Prepare location string
        location_str = None
        if metadata and metadata.location:
            if metadata.location.address:
                location_str = metadata.location.address
            else:
                location_str = f"{metadata.location.latitude:.6f}, {metadata.location.longitude:.6f}"
        
        # Create detection record
        detection = Detection(
            timestamp=metadata.timestamp if metadata else datetime.now(),
            confidence=analysis_result["confidence"],
            crash_detected=analysis_result["crash"],
            location=location_str,
            victim_name=metadata.victim_name if metadata else None,
            guardian_phone=metadata.guardian_phone if metadata else None,
            gps_latitude=metadata.location.latitude if metadata and metadata.location else None,
            gps_longitude=metadata.location.longitude if metadata and metadata.location else None,
            processing_time_ms=processing_time_ms,
            frame_count=len(frames),
            metadata=str(analysis_result.get("reasoning", ""))
        )
        
        db.add(detection)
        db.commit()
        db.refresh(detection)
        
        # Trigger alerts if crash detected
        if analysis_result["crash"] and analysis_result["confidence"] >= 0.5:
            background_tasks.add_task(
                trigger_emergency_alerts,
                detection.id,
                location_str,
                metadata.victim_name if metadata else None,
                metadata.guardian_phone if metadata else None
            )
        
        # Create response
        detection_result = DetectionResult(
            crash_detected=analysis_result["crash"],
            confidence=analysis_result["confidence"],
            timestamp=detection.timestamp,
            location=location_str,
            processing_time_ms=processing_time_ms,
            frame_count=len(frames)
        )
        
        message = f"Video processed successfully. Crash detected: {analysis_result['crash']}"
        
        return UploadResponse(
            success=True,
            detection=detection_result,
            detection_id=detection.id,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing video upload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Video processing failed: {str(e)}")


async def process_image_upload(
    image_files: List[UploadFile],
    metadata: Optional[UploadMetadata],
    db: Session,
    start_time: float,
    background_tasks: BackgroundTasks
) -> UploadResponse:
    """
    Process multiple image files for crash detection.
    """
    try:
        # Validate file types
        for img_file in image_files:
            if not img_file.content_type or not img_file.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail=f"Invalid image file type: {img_file.filename}")
        
        # Read all images
        image_bytes_list = []
        for img_file in image_files:
            img_bytes = await img_file.read()
            if not video_processor.validate_image_file(img_bytes):
                raise HTTPException(status_code=400, detail=f"Invalid image file: {img_file.filename}")
            image_bytes_list.append(img_bytes)
        
        # Process images
        processed_frames = video_processor.process_image_frames(image_bytes_list)
        
        if not processed_frames:
            raise HTTPException(status_code=400, detail="No valid images could be processed")
        
        # Analyze frames with Gemini
        analysis_result = await gemini_service.analyze_multiple_frames(processed_frames)
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Prepare location string
        location_str = None
        if metadata and metadata.location:
            if metadata.location.address:
                location_str = metadata.location.address
            else:
                location_str = f"{metadata.location.latitude:.6f}, {metadata.location.longitude:.6f}"
        
        # Create detection record
        detection = Detection(
            timestamp=metadata.timestamp if metadata else datetime.now(),
            confidence=analysis_result["confidence"],
            crash_detected=analysis_result["crash"],
            location=location_str,
            victim_name=metadata.victim_name if metadata else None,
            guardian_phone=metadata.guardian_phone if metadata else None,
            gps_latitude=metadata.location.latitude if metadata and metadata.location else None,
            gps_longitude=metadata.location.longitude if metadata and metadata.location else None,
            processing_time_ms=processing_time_ms,
            frame_count=len(processed_frames),
            metadata=str(analysis_result.get("reasoning", ""))
        )
        
        db.add(detection)
        db.commit()
        db.refresh(detection)
        
        # Trigger alerts if crash detected
        if analysis_result["crash"] and analysis_result["confidence"] >= 0.5:
            background_tasks.add_task(
                trigger_emergency_alerts,
                detection.id,
                location_str,
                metadata.victim_name if metadata else None,
                metadata.guardian_phone if metadata else None
            )
        
        # Create response
        detection_result = DetectionResult(
            crash_detected=analysis_result["crash"],
            confidence=analysis_result["confidence"],
            timestamp=detection.timestamp,
            location=location_str,
            processing_time_ms=processing_time_ms,
            frame_count=len(processed_frames)
        )
        
        message = f"Processed {len(processed_frames)} images successfully. Crash detected: {analysis_result['crash']}"
        
        return UploadResponse(
            success=True,
            detection=detection_result,
            detection_id=detection.id,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing image upload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Image processing failed: {str(e)}")


async def trigger_emergency_alerts(
    detection_id: int,
    location: Optional[str],
    victim_name: Optional[str],
    guardian_phone: Optional[str]
):
    """
    Background task to trigger emergency alerts.
    """
    try:
        # Use default authority phone from config
        authority_phone = settings.default_authority_phone
        
        # Use current time for alert timestamp
        alert_timestamp = datetime.now()
        
        # Create TTS message based on available location info
        tts_message = f"Crash detected at {location}." if location else "Crash detected."
        tts_message += " Emergency response required."
        
        # Trigger local TTS alert (non-blocking)
        logger.info(f"Triggering TTS alert: {tts_message}")
        speak(tts_message)
        
        # Trigger alerts via Bland service
        alert_results = await bland_service.trigger_emergency_alerts(
            authority_phone=authority_phone,
            guardian_phone=guardian_phone,
            location=location or "Unknown location",
            victim_name=victim_name,
            timestamp=alert_timestamp
        )
        
        logger.info(f"Emergency alerts triggered for detection {detection_id}: {alert_results}")
        
        # TODO: Store call results in database
        # This would involve creating Call records and saving them
        
    except Exception as e:
        logger.error(f"Error triggering emergency alerts for detection {detection_id}: {str(e)}")


@router.get("/health")
async def upload_health():
    """Health check for upload endpoint."""
    return {"status": "ok", "endpoint": "upload"}
