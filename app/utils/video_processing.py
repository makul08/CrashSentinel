"""
Video processing utilities for frame extraction and validation.
Uses OpenCV for video frame extraction and image processing.
"""

import cv2
import numpy as np
import logging
from typing import List, Tuple, Optional
from PIL import Image
import io
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)


class VideoProcessor:
    """Utility class for video processing operations."""
    
    def __init__(self):
        """Initialize video processor with default settings."""
        self.frame_sample_interval = settings.frame_sample_interval
        self.max_file_size_mb = settings.max_file_size_mb
    
    def validate_video_file(self, video_bytes: bytes) -> bool:
        """
        Validate if the video file is supported and within size limits.
        
        Args:
            video_bytes: Raw video file bytes
            
        Returns:
            True if valid, False otherwise
        """
        # Check file size
        file_size_mb = len(video_bytes) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            logger.error(f"Video file too large: {file_size_mb:.2f}MB (max: {self.max_file_size_mb}MB)")
            return False
        
        # Try to read video with OpenCV
        try:
            # Write bytes to temporary file-like object
            video_array = np.frombuffer(video_bytes, dtype=np.uint8)
            
            # Try to decode video
            cap = cv2.imdecode(video_array, cv2.IMREAD_UNCHANGED)
            if cap is None:
                # Try as video file
                temp_file = "temp_video.mp4"
                with open(temp_file, "wb") as f:
                    f.write(video_bytes)
                
                cap = cv2.VideoCapture(temp_file)
                if not cap.isOpened():
                    cap.release()
                    return False
                
                # Check if we can read at least one frame
                ret, frame = cap.read()
                cap.release()
                
                if not ret or frame is None:
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating video file: {str(e)}")
            return False
    
    def extract_frames_from_video(self, video_bytes: bytes, sample_interval: Optional[int] = None) -> List[bytes]:
        """
        Extract frames from video for analysis.
        
        Args:
            video_bytes: Raw video file bytes
            sample_interval: Number of frames to skip between samples (overrides default)
            
        Returns:
            List of frame bytes
        """
        if sample_interval is None:
            sample_interval = self.frame_sample_interval
        
        frames = []
        
        try:
            # Create temporary file for OpenCV
            temp_file = "temp_video.mp4"
            with open(temp_file, "wb") as f:
                f.write(video_bytes)
            
            # Open video with OpenCV
            cap = cv2.VideoCapture(temp_file)
            
            if not cap.isOpened():
                logger.error("Failed to open video file")
                return frames
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            duration = total_frames / fps if fps > 0 else 0
            
            logger.info(f"Processing video: {total_frames} frames, {fps:.2f} FPS, {duration:.2f}s duration")
            
            frame_count = 0
            extracted_count = 0
            
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    break
                
                # Sample frames at specified interval
                if frame_count % sample_interval == 0:
                    try:
                        # Convert frame to RGB
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        
                        # Convert to PIL Image and then to bytes
                        pil_image = Image.fromarray(frame_rgb)
                        
                        # Resize frame to reasonable size for API (reduce size)
                        max_dimension = 1024
                        if pil_image.width > max_dimension or pil_image.height > max_dimension:
                            pil_image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
                        
                        # Convert to bytes
                        img_byte_arr = io.BytesIO()
                        pil_image.save(img_byte_arr, format='JPEG', quality=85)
                        frame_bytes = img_byte_arr.getvalue()
                        
                        frames.append(frame_bytes)
                        extracted_count += 1
                        
                        logger.debug(f"Extracted frame {extracted_count} at position {frame_count}")
                        
                    except Exception as e:
                        logger.error(f"Error processing frame {frame_count}: {str(e)}")
                        continue
                
                frame_count += 1
                
                # Limit number of frames to prevent excessive processing
                if extracted_count >= 20:  # Maximum 20 frames per video
                    logger.info(f"Reached maximum frame limit ({extracted_count}), stopping extraction")
                    break
            
            cap.release()
            
            # Clean up temporary file
            import os
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            logger.info(f"Extracted {len(frames)} frames from video (sampled every {sample_interval} frames)")
            
            return frames
            
        except Exception as e:
            logger.error(f"Error extracting frames from video: {str(e)}")
            return frames
    
    def validate_image_file(self, image_bytes: bytes) -> bool:
        """
        Validate if the image file is supported.
        
        Args:
            image_bytes: Raw image file bytes
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check file size
            file_size_mb = len(image_bytes) / (1024 * 1024)
            if file_size_mb > self.max_file_size_mb:
                logger.error(f"Image file too large: {file_size_mb:.2f}MB (max: {self.max_file_size_mb}MB)")
                return False
            
            # Try to open with PIL
            image = Image.open(io.BytesIO(image_bytes))
            
            # Verify image can be processed
            image.verify()
            
            # Reopen for actual processing (verify() closes the file)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if image.mode not in ['RGB', 'RGBA']:
                image = image.convert('RGB')
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating image file: {str(e)}")
            return False
    
    def process_image_frames(self, image_bytes_list: List[bytes]) -> List[bytes]:
        """
        Process and validate a list of image frames.
        
        Args:
            image_bytes_list: List of raw image bytes
            
        Returns:
            List of processed image bytes
        """
        processed_frames = []
        
        for i, image_bytes in enumerate(image_bytes_list):
            try:
                if self.validate_image_file(image_bytes):
                    # Process image (resize if needed)
                    image = Image.open(io.BytesIO(image_bytes))
                    
                    # Resize to reasonable size
                    max_dimension = 1024
                    if image.width > max_dimension or image.height > max_dimension:
                        image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
                    
                    # Convert to RGB and save as JPEG
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    
                    img_byte_arr = io.BytesIO()
                    image.save(img_byte_arr, format='JPEG', quality=85)
                    processed_bytes = img_byte_arr.getvalue()
                    
                    processed_frames.append(processed_bytes)
                    logger.debug(f"Processed image frame {i+1}")
                else:
                    logger.warning(f"Skipping invalid image frame {i+1}")
                    
            except Exception as e:
                logger.error(f"Error processing image frame {i+1}: {str(e)}")
                continue
        
        logger.info(f"Processed {len(processed_frames)} out of {len(image_bytes_list)} image frames")
        return processed_frames
    
    def get_video_info(self, video_bytes: bytes) -> dict:
        """
        Get basic information about the video file.
        
        Args:
            video_bytes: Raw video file bytes
            
        Returns:
            Dictionary with video information
        """
        info = {
            "valid": False,
            "duration": 0,
            "fps": 0,
            "frame_count": 0,
            "width": 0,
            "height": 0,
            "file_size_mb": len(video_bytes) / (1024 * 1024)
        }
        
        try:
            # Create temporary file
            temp_file = "temp_video_info.mp4"
            with open(temp_file, "wb") as f:
                f.write(video_bytes)
            
            cap = cv2.VideoCapture(temp_file)
            
            if cap.isOpened():
                info["valid"] = True
                info["frame_count"] = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                info["fps"] = cap.get(cv2.CAP_PROP_FPS)
                info["width"] = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                info["height"] = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                
                if info["fps"] > 0:
                    info["duration"] = info["frame_count"] / info["fps"]
            
            cap.release()
            
            # Clean up
            import os
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
        except Exception as e:
            logger.error(f"Error getting video info: {str(e)}")
        
        return info


# Global processor instance
video_processor = VideoProcessor()
