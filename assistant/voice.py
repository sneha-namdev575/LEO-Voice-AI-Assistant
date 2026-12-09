import pyttsx3
import speech_recognition as sr


def speak(text):
    engine = pyttsx3.init()

    voices = engine.getProperty("voices")
    engine.setProperty("voice", voices[0].id)

    engine.setProperty("rate", 120)
    engine.setProperty("volume", 1.0)

    engine.say(text)
    engine.runAndWait()

    engine.stop()

def listen():
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8
    recognizer.non_speaking_duration = 0.4

    try:
        with sr.Microphone(device_index=1) as source:
            print("Listening... Please speak now.")

            recognizer.adjust_for_ambient_noise(
                source, duration=0.8
            )

            audio = recognizer.listen(
                source,
                timeout=8,
                phrase_time_limit=4
            )

        command = recognizer.recognize_google(
            audio,
            language="en-IN"
        )

        command = command.lower().strip()
        print("Recognized:", repr(command))
        return command

    except sr.WaitTimeoutError:
        print("No speech detected.")
        return ""

    except sr.UnknownValueError:
        print("Speech was not recognized.")
        return ""

    except sr.RequestError as e:
        print("Recognition service error:", e)
        return ""

    except Exception as e:
        print("Microphone error:", e)
        return ""