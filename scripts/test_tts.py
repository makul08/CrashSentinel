"""
Test script for TTS functionality in CrashSentinel.
Run this script to test the text-to-speech output.
"""
import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = str(Path(__file__).parent.parent)
sys.path.insert(0, project_root)

from app.utils import speak

def test_tts():
    """Test the TTS functionality with and without location information."""
    print("Testing TTS functionality...")
    print("You should hear two audio messages:")
    print("1. 'Crash detected. Emergency response required.'")
    print("2. 'Crash detected at Times Square, New York. Emergency response required.'")
    print("\nMake sure your speakers are turned on and volume is up.")
    
    # Test without location
    print("\nPlaying first message (no location)...")
    speak("Crash detected. Emergency response required.")
    
    # Wait for the first message to finish
    input("Press Enter to play the second message...")
    
    # Test with location
    print("\nPlaying second message (with location)...")
    speak("Crash detected at Times Square, New York. Emergency response required.")
    
    print("\nTest complete! If you heard both messages, the TTS system is working correctly.")

if __name__ == "__main__":
    test_tts()
