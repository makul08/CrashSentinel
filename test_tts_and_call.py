import asyncio
import pyttsx3
import threading
from typing import Optional

class TestEmergencySystem:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 170)
        self.engine.setProperty('volume', 1.0)

    def tts_speak(self, text: str):
        """Test TTS functionality"""
        print(f"🔊 TTS: {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    async def make_emergency_call(self, phone_number: str, message: str):
        """Simulate emergency call"""
        print(f"📞 Calling {phone_number}...")
        print(f"📢 Call message: {message}")
        # Simulate call delay
        await asyncio.sleep(3)
        print("✅ Call completed")

    async def trigger_emergency(self, location: str, phone_number: str):
        """Test full emergency flow"""
        print("🚨 EMERGENCY TEST STARTING 🚨")
        print("=" * 40)
        
        # 1. TTS Alert
        tts_message = f"Emergency! Crash detected at {location}. Calling emergency services."
        self.tts_speak(tts_message)
        
        # 2. Make emergency call
        call_message = f"Emergency alert: Crash detected at {location}. Immediate assistance required."
        await self.make_emergency_call(phone_number, call_message)
        
        print("=" * 40)
        print("✅ EMERGENCY TEST COMPLETE")

async def main():
    test_system = TestEmergencySystem()
    
    # Test configuration
    test_location = "Times Square, New York"
    test_phone = "+1234567890"  # Replace with actual test number
    
    print("Starting emergency system test...")
    print(f"Location: {test_location}")
    print(f"Phone: {test_phone}")
    print("=" * 40)
    
    await test_system.trigger_emergency(
        location=test_location,
        phone_number=test_phone
    )

if __name__ == "__main__":
    asyncio.run(main())