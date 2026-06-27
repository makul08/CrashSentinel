import pyttsx3

def test_tts():
    engine = pyttsx3.init()
    print("Testing TTS - You should hear a test message...")
    engine.say("This is a test of the TTS system. If you can hear this, it's working!")
    engine.runAndWait()
    print("Did you hear the message?")

if __name__ == "__main__":
    test_tts()
