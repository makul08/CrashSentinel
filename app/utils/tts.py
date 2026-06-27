"""
Text-to-Speech (TTS) utility for local audio alerts.
Uses pyttsx3 for offline, cross-platform TTS functionality.
"""
import threading
import queue
import logging
from typing import Optional

# Initialize logger
logger = logging.getLogger(__name__)

class TTSManager:
    """Manages text-to-speech functionality with thread-safe operations."""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TTSManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            try:
                import pyttsx3
                self.engine = pyttsx3.init()
                # Configure default settings
                self.engine.setProperty('rate', 170)  # Speech rate (words per minute)
                self.engine.setProperty('volume', 1.0)  # Max volume (0.0 to 1.0)
                
                # Get available voices and try to find a good default
                voices = self.engine.getProperty('voices')
                if voices:
                    self.engine.setProperty('voice', voices[0].id)  # Use first available voice
                
                self._initialized = True
                logger.info("TTS engine initialized successfully")
                
            except ImportError:
                logger.warning("pyttsx3 not installed. TTS alerts will be disabled.")
                self.engine = None
            except Exception as e:
                logger.error(f"Failed to initialize TTS engine: {e}")
                self.engine = None
    
    def speak(self, text: str) -> bool:
        """
        Speak the given text asynchronously using a background thread.
        
        Args:
            text: The text to be spoken
            
        Returns:
            bool: True if the speak request was queued, False if TTS is not available
        """
        if not self.engine or not text:
            return False
            
        try:
            # Start a new thread for each speech request
            thread = threading.Thread(
                target=self._speak_worker,
                args=(text,),
                daemon=True,  # Allow program to exit even if thread is running
                name=f"TTS-{threading.get_ident()}"
            )
            thread.start()
            return True
        except Exception as e:
            logger.error(f"Failed to start TTS thread: {e}")
            return False
    
    def _speak_worker(self, text: str) -> None:
        """Worker function that runs in a separate thread to speak the text."""
        try:
            if self.engine:
                self.engine.say(text)
                self.engine.runAndWait()
        except Exception as e:
            logger.error(f"Error in TTS worker: {e}")

# Global instance
tts_manager = TTSManager()

def speak(text: str) -> bool:
    """
    Public function to speak the given text asynchronously.
    
    Args:
        text: The text to be spoken
        
    Returns:
        bool: True if the speak request was queued, False otherwise
    """
    return tts_manager.speak(text)
