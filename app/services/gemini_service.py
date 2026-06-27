"""
Gemini Vision API integration for crash detection.
Uses Google's Gemini Vision API to analyze image frames for crash detection.
"""

import base64
import logging
from typing import Dict, Any, Optional
import google.generativeai as genai
from PIL import Image
import io
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)


class GeminiService:
    """Service for interacting with Google Gemini Vision API."""
    
    def __init__(self):
        """Initialize Gemini service with API key."""
        self.api_key = settings.gemini_api_key
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not configured")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(settings.gemini_model_name)
        
        # Crash detection prompt
        self.crash_detection_prompt = """
        Analyze this image frame for any signs of a vehicle crash or accident.
        Look for:
        - Damaged vehicles (dents, broken windows, deployed airbags)
        - Debris on road
        - Vehicles in unusual positions
        - Emergency services presence
        - Smoke or fire
        - Injured people
        
        Respond with a JSON object:
        {
            "crash_detected": true/false,
            "confidence": 0.0-1.0,
            "reasoning": "brief explanation of what was observed"
        }
        
        Be conservative in detection - only mark as crash if you have high confidence.
        """
    
    def encode_image_to_base64(self, image_bytes: bytes) -> str:
        """
        Convert image bytes to base64 string.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            Base64 encoded image string
        """
        try:
            base64_string = base64.b64encode(image_bytes).decode('utf-8')
            return base64_string
        except Exception as e:
            logger.error(f"Error encoding image to base64: {str(e)}")
            raise
    
    def prepare_image_for_gemini(self, image_bytes: bytes) -> Image.Image:
        """
        Prepare image for Gemini API processing.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            PIL Image object
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            return image
        except Exception as e:
            logger.error(f"Error preparing image for Gemini: {str(e)}")
            raise
    
    def analyze_frame_for_crash(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Analyze a single image frame for crash detection.
        
        Args:
            image_bytes: Raw image bytes to analyze
            
        Returns:
            Dictionary with crash detection results:
            {
                "crash": bool,
                "confidence": float,
                "reasoning": str
            }
        """
        try:
            # Prepare image
            image = self.prepare_image_for_gemini(image_bytes)
            
            # Generate content with Gemini
            response = self.model.generate_content([
                self.crash_detection_prompt,
                image
            ])
            
            # Parse response
            response_text = response.text.strip()
            
            # Try to extract JSON from response
            import json
            try:
                # Look for JSON in the response
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}') + 1
                if start_idx != -1 and end_idx != -1:
                    json_str = response_text[start_idx:end_idx]
                    result = json.loads(json_str)
                else:
                    # Fallback parsing
                    result = self._parse_text_response(response_text)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse JSON from Gemini response: {response_text}")
                result = self._parse_text_response(response_text)
            
            # Validate and normalize result
            crash_detected = bool(result.get('crash_detected', False))
            confidence = float(result.get('confidence', 0.0))
            reasoning = result.get('reasoning', 'No reasoning provided')
            
            # Ensure confidence is within valid range
            confidence = max(0.0, min(1.0, confidence))
            
            logger.info(f"Crash analysis completed: detected={crash_detected}, confidence={confidence}")
            
            return {
                "crash": crash_detected,
                "confidence": confidence,
                "reasoning": reasoning
            }
            
        except Exception as e:
            logger.error(f"Error analyzing frame for crash: {str(e)}")
            # Return safe default on error
            return {
                "crash": False,
                "confidence": 0.0,
                "reasoning": f"Analysis failed: {str(e)}"
            }
    
    def _parse_text_response(self, response_text: str) -> Dict[str, Any]:
        """
        Fallback parser for non-JSON responses.
        
        Args:
            response_text: Raw response text from Gemini
            
        Returns:
            Parsed result dictionary
        """
        response_lower = response_text.lower()
        
        # Simple keyword-based detection
        crash_keywords = ['crash', 'accident', 'damaged', 'collision', 'wreck', 'debris']
        crash_detected = any(keyword in response_lower for keyword in crash_keywords)
        
        # Estimate confidence based on keyword presence
        confidence = 0.0
        if crash_detected:
            keyword_count = sum(1 for keyword in crash_keywords if keyword in response_lower)
            confidence = min(0.9, 0.3 + (keyword_count * 0.2))
        
        return {
            "crash_detected": crash_detected,
            "confidence": confidence,
            "reasoning": response_text[:200] + "..." if len(response_text) > 200 else response_text
        }
    
    async def analyze_multiple_frames(self, frame_bytes_list: list[bytes]) -> Dict[str, Any]:
        """
        Analyze multiple frames and aggregate results.
        
        Args:
            frame_bytes_list: List of image frame bytes
            
        Returns:
            Aggregated crash detection results
        """
        if not frame_bytes_list:
            return {
                "crash": False,
                "confidence": 0.0,
                "frame_results": [],
                "reasoning": "No frames provided"
            }
        
        frame_results = []
        crash_votes = 0
        total_confidence = 0.0
        
        for i, frame_bytes in enumerate(frame_bytes_list):
            try:
                result = self.analyze_frame_for_crash(frame_bytes)
                frame_results.append({
                    "frame_index": i,
                    "result": result
                })
                
                if result["crash"]:
                    crash_votes += 1
                total_confidence += result["confidence"]
                
            except Exception as e:
                logger.error(f"Error analyzing frame {i}: {str(e)}")
                frame_results.append({
                    "frame_index": i,
                    "error": str(e)
                })
        
        # Aggregate results
        total_frames = len(frame_bytes_list)
        crash_ratio = crash_votes / total_frames
        avg_confidence = total_confidence / total_frames
        
        # Determine final crash detection based on majority vote and confidence
        crash_detected = crash_ratio >= 0.5 and avg_confidence >= 0.3
        
        final_confidence = avg_confidence if crash_detected else (1.0 - avg_confidence)
        
        reasoning = f"Analyzed {total_frames} frames. {crash_votes} frames indicated crash. "
        reasoning += f"Average confidence: {avg_confidence:.3f}"
        
        logger.info(f"Multi-frame analysis: crash={crash_detected}, confidence={final_confidence:.3f}")
        
        return {
            "crash": crash_detected,
            "confidence": final_confidence,
            "frame_results": frame_results,
            "reasoning": reasoning,
            "frames_analyzed": total_frames,
            "crash_votes": crash_votes
        }


# Global service instance
gemini_service = GeminiService()
