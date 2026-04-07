def get_voice_input() -> str:
    """
    Capture audio from the microphone and convert it to text
    using Google's free Speech Recognition API.

    Returns the recognized text string, or empty string on failure.

    Requirements:
        pip install speechrecognition pyaudio
    """
    try:
        import speech_recognition as sr
    except ImportError:
        print(
            "[Voice] speech_recognition is not installed.\n"
            "        Run: pip install speechrecognition pyaudio"
        )
        return ""

    recognizer = sr.Recognizer()

    print("\n[Voice] 🎙️  Listening... Speak now.")

    try:
        with sr.Microphone() as source:
            # Adjust for ambient noise (1 second calibration)
            recognizer.adjust_for_ambient_noise(source, duration=1)
            print("[Voice] Ready — go ahead!")
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)

        print("[Voice] Processing speech...")
        text = recognizer.recognize_google(audio)
        print(f'[Voice] Recognized: "{text}"')
        return text

    except sr.WaitTimeoutError:
        print("[Voice] No speech detected within timeout. Try again.")
        return ""
    except sr.UnknownValueError:
        print("[Voice] Could not understand the audio. Please speak clearly.")
        return ""
    except sr.RequestError as e:
        print(f"[Voice] Speech Recognition service error: {e}")
        return ""
    except OSError as e:
        print(f"[Voice] Microphone not available: {e}")
        return ""
