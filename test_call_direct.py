import asyncio
import os
import aiohttp
from dotenv import load_dotenv

async def make_call(phone_number: str, message: str):
    """Make a call using Bland AI API directly"""
    load_dotenv()
    # Updated to use BLAND_API_KEY instead of BLAND_AI_API_KEY
    api_key = os.getenv("BLAND_API_KEY")
    
    if not api_key:
        print("❌ Error: BLAND_API_KEY not found in .env file")
        print("Please make sure your .env file has BLAND_API_KEY=your_key_here")
        return
        
    print(f"🔑 Using API Key: {api_key[:5]}...{api_key[-5:]}")
    print(f"📞 Calling: {phone_number}")
    print(f"💬 Message: {message}")
    
    url = "https://api.bland.ai/v1/calls"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    data = {
        "phone_number": phone_number,
        "task": message,
        "voice_id": "rachel"  # You can change the voice if needed
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            print("\n⏳ Sending request to Bland AI...")
            async with session.post(url, json=data, headers=headers) as response:
                result = await response.json()
                
                if response.status == 200:
                    print("\n✅ Call initiated successfully!")
                    print(f"Call ID: {result.get('call_id')}")
                    print(f"Status: {result.get('status')}")
                else:
                    print(f"\n❌ Error from Bland AI: {result.get('message', 'Unknown error')}")
                    print(f"Status Code: {response.status}")
                    print(f"Response: {result}")
    
    except Exception as e:
        print(f"\n❌ Error making call: {str(e)}")

async def main():
    print("🚀 Bland AI Direct Call Tester")
    print("=" * 50)
    
    # Get phone number input
    phone_number = input("Enter phone number (with country code, e.g., +1234567890): ").strip()
    if not phone_number.startswith('+'):
        print("Please include country code (e.g., +1 for US)")
        return
    
    # Test message
    message = "This is a test call from CrashSentinel. This message confirms that the emergency call system is working correctly."
    
    print("\n" + "=" * 50)
    await make_call(phone_number, message)
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main())