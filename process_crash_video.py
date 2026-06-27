import os
import cv2
import base64
import asyncio
import aiohttp
import pyttsx3
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

class CrashDetector:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
            
        self.bland_api_key = os.getenv("BLAND_API_KEY")
        self.video_path = "videos/crash_test_video.mp4"
        # Using the correct Gemini Vision model
        self.api_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
        
        # Initialize video capture
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            raise Exception(f"Error: Could not open video file {self.video_path}")

    async def process_frame(self, frame):
        """Simulate crash detection for testing TTS and emergency call functionality"""
        # For demonstration, we'll simulate a crash detection after processing 10 frames
        frame_count = getattr(self, 'frame_count', 0) + 1
        self.frame_count = frame_count
        
        # Simulate finding a crash after 10 frames
        if frame_count == 10:
            print("\n🚨 SIMULATED CRASH DETECTED! 🚨")
            return True
            
        # Show progress
        if frame_count % 10 == 0:
            print(f"\rProcessing frame {frame_count} (Simulation Mode)", end="", flush=True)
            
        return False

    async def make_emergency_call(self, location="unknown location"):
        """Make emergency call using Twilio"""
        from twilio.rest import Client
        from twilio.twiml.voice_response import VoiceResponse
        
        # Get Twilio credentials from environment
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_PHONE_NUMBER')
        to_number = os.getenv('EMERGENCY_CONTACT_NUMBER')
        
        if not all([account_sid, auth_token, from_number, to_number]):
            print("⚠️ Twilio credentials not properly configured in .env file")
            return

        message = f"EMERGENCY ALERT! A vehicle crash has been detected at {location}. " \
                 "Immediate assistance is required. This is an automated alert from CrashSentinel."
        
        print(f"\n📞 TWILIO CALL INITIATED:")
        print(f"   From: {from_number}")
        print(f"   To: {to_number}")
        print(f"   Message: {message}")
        
        try:
            client = Client(account_sid, auth_token)
            
            # Create a TwiML response for the call
            response = VoiceResponse()
            response.say(message, voice='woman', language='en-US')
            
            # Make the call
            call = client.calls.create(
                twiml=str(response),
                to=to_number,
                from_=from_number
            )
            
            print(f"   Call SID: {call.sid}")
            print("✅ Emergency call initiated successfully")
            
        except Exception as e:
            print(f"⚠️ Error making Twilio call: {str(e)}")
            print("Please check your Twilio credentials and account balance.")

    async def process_video(self):
        print("🚗 Starting SIMULATED crash detection on video...")
        print("   Running in simulation mode - will trigger a simulated crash detection")
        
        # Reset frame counter
        self.frame_count = 0
        crash_detected = False
        
        while self.cap.isOpened() and not crash_detected and self.frame_count < 100:  # Limit to 100 frames for demo
            ret, frame = self.cap.read()
            if not ret:
                break
                
            # Process the frame
            crash_detected = await self.process_frame(frame)
            
            # Add a small delay to simulate processing time
            await asyncio.sleep(0.1)
            
        self.cap.release()
        
        if crash_detected:
            location = "Simulated Crash Location"
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Enhanced TTS message
            tts_message = f"EMERGENCY ALERT! Vehicle crash detected at {location} on {timestamp}. Dispatching emergency services."
            print(f"\n🔊 TTS: {tts_message}")
            
            try:
                # Initialize TTS engine
                engine = pyttsx3.init()
                engine.say(tts_message)
                engine.runAndWait()
                
                # Make emergency call
                await self.make_emergency_call(location)
                
            except Exception as e:
                print(f"\n⚠️ Error in TTS or call system: {str(e)}")
                print("Make sure you have pyttsx3 installed: pip install pyttsx3")
        else:
            print("\n✅ No crash detected in the video.")

async def main():
    try:
        detector = CrashDetector()
        await detector.process_video()
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())