import asyncio
import os
from dotenv import load_dotenv
from app.services.bland_service import BlandService

async def test_bland_call():
    load_dotenv()
    
    # Initialize the service
    bland_service = BlandService()
    
    # Test phone number - replace with your actual number
    test_number = input("Enter your phone number (with country code, e.g., +1234567890): ").strip()
    
    print("\n🔍 Testing Bland AI Call...")
    print("=" * 40)
    
    try:
        print("📞 Attempting to place call...")
        
        # Make a simple test call
        call_result = await bland_service.make_call(
            phone_number=test_number,
            message="This is a test call from CrashSentinel. This message confirms that the emergency call system is working correctly."
        )
        
        print("\n📞 Call Details:")
        print("-" * 20)
        print(f"Status: {call_result.get('status', 'unknown')}")
        print(f"Call ID: {call_result.get('call_id', 'N/A')}")
        print(f"Message: {call_result.get('message', 'No additional details')}")
        
        if call_result.get('status') == 'success':
            print("\n✅ Call initiated successfully! You should receive a call shortly.")
        else:
            print("\n❌ Call failed to initiate. Please check the error details above.")
        
    except Exception as e:
        print(f"\n❌ Error making call: {str(e)}")
        print("\nTroubleshooting Tips:")
        print("1. Check your Bland AI API key in the .env file")
        print("2. Ensure your account has sufficient credits")
        print("3. Verify the phone number format (include country code, e.g., +1 for US)")
        print("4. Check your internet connection")
    
    print("\n" + "=" * 40)

if __name__ == "__main__":
    print("🚀 Bland AI Call Tester")
    print("=" * 40)
    asyncio.run(test_bland_call())