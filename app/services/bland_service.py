"""
Bland AI integration for emergency voice calls.
Handles voice call placement to authorities and guardians.
"""

import asyncio
import logging
import json
from typing import Dict, Any, Optional
import aiohttp
from datetime import datetime, timedelta
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)


class BlandService:
    """Service for interacting with Bland AI voice API."""
    
    def __init__(self):
        """Initialize Bland service with API key."""
        self.api_key = settings.bland_api_key
        if not self.api_key:
            raise ValueError("BLAND_API_KEY not configured")
        
        self.base_url = settings.bland_api_base_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Voice call templates
        self.authority_template = (
            "Emergency alert: This is an automated message from CrashSentinel. "
            "A vehicle crash has been detected at {location} at {timestamp}. "
            "Immediate emergency response is requested. "
            "Please dispatch emergency services to this location immediately. "
            "This is an automated emergency alert system."
        )
        
        self.guardian_template = (
            "Dear family member, this is CrashSentinel with an important notification. "
            "We are sorry to inform you that {victim_name} may have been involved in a vehicle crash at {location}. "
            "Authorities have been notified and are responding to the incident. "
            "Please remain reachable for further updates. "
            "If you have any questions, please contact local authorities. "
            "This is an automated safety notification system."
        )
    
    def format_authority_message(self, location: str, timestamp: datetime) -> str:
        """
        Format the emergency message for authorities.
        
        Args:
            location: Location of the incident
            timestamp: Time of the incident
            
        Returns:
            Formatted emergency message
        """
        formatted_timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        return self.authority_template.format(
            location=location,
            timestamp=formatted_timestamp
        )
    
    def format_guardian_message(self, victim_name: str, location: str) -> str:
        """
        Format the notification message for guardians.
        
        Args:
            victim_name: Name of the victim
            location: Location of the incident
            
        Returns:
            Formatted guardian message
        """
        return self.guardian_template.format(
            victim_name=victim_name or "the individual",
            location=location
        )
    
    async def make_call(self, phone: str, message: str, call_type: str) -> Dict[str, Any]:
        """
        Make a voice call using Bland AI API.
        
        Args:
            phone: Phone number to call (with country code)
            message: Message to be delivered
            call_type: Type of call ('authority' or 'guardian')
            
        Returns:
            Dictionary with call results
        """
        try:
            # Prepare request payload
            payload = {
                "phone_number": phone,
                "voice": "maya",  # Professional voice
                "task": f"Deliver emergency {call_type} notification",
                "model": "base",
                "language": "english",
                "max_duration": 60,
                "answering_machine_config": "continue",
                "record": True,
                "amd": True,  # Answering machine detection
                "interruption_threshold": 100,
                "voicemail_message": message,
                "prompt": message,
                "first_sentence": message[:100] + "..." if len(message) > 100 else message
            }
            
            # Make API request
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/calls",
                    headers=self.headers,
                    json=payload
                ) as response:
                    response_data = await response.json()
                    
                    if response.status == 200:
                        call_id = response_data.get("call_id")
                        logger.info(f"Call initiated successfully: {call_id} to {phone}")
                        
                        return {
                            "success": True,
                            "call_id": call_id,
                            "status": "initiated",
                            "phone": phone,
                            "message": message,
                            "call_type": call_type,
                            "response": response_data
                        }
                    else:
                        error_msg = response_data.get("error", "Unknown error")
                        logger.error(f"Failed to initiate call to {phone}: {error_msg}")
                        
                        return {
                            "success": False,
                            "error": error_msg,
                            "status": "failed",
                            "phone": phone,
                            "message": message,
                            "call_type": call_type,
                            "response": response_data
                        }
        
        except Exception as e:
            logger.error(f"Exception making call to {phone}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "status": "failed",
                "phone": phone,
                "message": message,
                "call_type": call_type
            }
    
    async def call_authority(self, authority_phone: str, location: str, timestamp: datetime) -> Dict[str, Any]:
        """
        Place immediate call to emergency authority.
        
        Args:
            authority_phone: Authority phone number
            location: Location of incident
            timestamp: Time of incident
            
        Returns:
            Call result dictionary
        """
        message = self.format_authority_message(location, timestamp)
        
        logger.info(f"Initiating authority call to {authority_phone} for location: {location}")
        
        result = await self.make_call(
            phone=authority_phone,
            message=message,
            call_type="authority"
        )
        
        if result["success"]:
            logger.info(f"Authority call initiated successfully: {result['call_id']}")
        else:
            logger.error(f"Authority call failed: {result.get('error', 'Unknown error')}")
        
        return result
    
    async def call_guardian(self, guardian_phone: str, victim_name: str, location: str) -> Dict[str, Any]:
        """
        Place call to victim's guardian.
        
        Args:
            guardian_phone: Guardian phone number
            victim_name: Name of the victim
            location: Location of incident
            
        Returns:
            Call result dictionary
        """
        message = self.format_guardian_message(victim_name, location)
        
        logger.info(f"Initiating guardian call to {guardian_phone} for victim: {victim_name}")
        
        result = await self.make_call(
            phone=guardian_phone,
            message=message,
            call_type="guardian"
        )
        
        if result["success"]:
            logger.info(f"Guardian call initiated successfully: {result['call_id']}")
        else:
            logger.error(f"Guardian call failed: {result.get('error', 'Unknown error')}")
        
        return result
    
    async def schedule_guardian_call(self, guardian_phone: str, victim_name: str, location: str, delay_seconds: int = 60) -> Dict[str, Any]:
        """
        Schedule a guardian call with delay.
        
        Args:
            guardian_phone: Guardian phone number
            victim_name: Name of the victim
            location: Location of incident
            delay_seconds: Delay before making the call
            
        Returns:
            Scheduled call information
        """
        logger.info(f"Scheduling guardian call to {guardian_phone} in {delay_seconds} seconds")
        
        # Schedule the call
        async def delayed_call():
            await asyncio.sleep(delay_seconds)
            return await self.call_guardian(guardian_phone, victim_name, location)
        
        # Start the delayed call in background
        task = asyncio.create_task(delayed_call())
        
        scheduled_time = datetime.now() + timedelta(seconds=delay_seconds)
        
        return {
            "success": True,
            "status": "scheduled",
            "phone": guardian_phone,
            "victim_name": victim_name,
            "location": location,
            "scheduled_for": scheduled_time,
            "delay_seconds": delay_seconds,
            "task_id": id(task)
        }
    
    async def get_call_status(self, call_id: str) -> Dict[str, Any]:
        """
        Get the status of a previously initiated call.
        
        Args:
            call_id: Bland AI call ID
            
        Returns:
            Call status information
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/calls/{call_id}",
                    headers=self.headers
                ) as response:
                    response_data = await response.json()
                    
                    if response.status == 200:
                        return {
                            "success": True,
                            "call_id": call_id,
                            "status": response_data.get("status", "unknown"),
                            "duration": response_data.get("duration"),
                            "recording_url": response_data.get("recording_url"),
                            "response": response_data
                        }
                    else:
                        error_msg = response_data.get("error", "Unknown error")
                        return {
                            "success": False,
                            "error": error_msg,
                            "call_id": call_id,
                            "response": response_data
                        }
        
        except Exception as e:
            logger.error(f"Exception getting call status for {call_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "call_id": call_id
            }
    
    async def trigger_emergency_alerts(self, authority_phone: str, guardian_phone: Optional[str], 
                                     location: str, victim_name: Optional[str], timestamp: datetime) -> Dict[str, Any]:
        """
        Trigger complete emergency alert sequence.
        
        Args:
            authority_phone: Authority phone number
            guardian_phone: Guardian phone number (optional)
            location: Location of incident
            victim_name: Name of victim (optional)
            timestamp: Time of incident
            
        Returns:
            Complete alert results
        """
        results = {
            "success": True,
            "authority_call": None,
            "guardian_call": None,
            "errors": []
        }
        
        # Immediate authority call
        try:
            authority_result = await self.call_authority(authority_phone, location, timestamp)
            results["authority_call"] = authority_result
            
            if not authority_result["success"]:
                results["success"] = False
                results["errors"].append(f"Authority call failed: {authority_result.get('error', 'Unknown error')}")
        
        except Exception as e:
            logger.error(f"Exception in authority call: {str(e)}")
            results["authority_call"] = {"success": False, "error": str(e)}
            results["success"] = False
            results["errors"].append(f"Authority call exception: {str(e)}")
        
        # Schedule guardian call if phone number provided
        if guardian_phone:
            try:
                guardian_result = await self.schedule_guardian_call(
                    guardian_phone, victim_name, location
                )
                results["guardian_call"] = guardian_result
                
                if not guardian_result["success"]:
                    results["errors"].append(f"Guardian call scheduling failed: {guardian_result.get('error', 'Unknown error')}")
            
            except Exception as e:
                logger.error(f"Exception in guardian call scheduling: {str(e)}")
                results["guardian_call"] = {"success": False, "error": str(e)}
                results["errors"].append(f"Guardian call exception: {str(e)}")
        else:
            logger.info("No guardian phone provided - skipping guardian call")
            results["guardian_call"] = {"success": True, "status": "skipped", "reason": "No phone number provided"}
        
        return results


# Global service instance
bland_service = BlandService()
