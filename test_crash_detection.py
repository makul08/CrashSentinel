import asyncio
from app.services.bland_service import BlandService
from app.utils import speak

async def test_crash_detection():
    print("🚗 Simulating crash detection...")
    
    # Simulate crash detection
    location = "Times Square, New York"
    victim_name = "John Doe"
    
    # Initialize services
    bland_service = BlandService()
    
    # 1. First, trigger TTS alert
    tts_message = f"Crash detected at {location}. Emergency response required."
    print(f"🔊 Playing TTS: {tts_message}")
    speak(tts_message)
    
    # 2. Then make the emergency call
    print("📞 Making emergency call...")
    authority_phone = "+1234567890"  # Replace with actual number
    guardian_phone = "+1987654321"   # Replace with actual number
    
    await bland_service.trigger_emergency_alerts(
        authority_phone=authority_phone,
        guardian_phone=guardian_phone,
        location=location,
        victim_name=victim_name
    )
    
    print("✅ Test completed!")

if __name__ == "__main__":
    asyncio.run(test_crash_detection())