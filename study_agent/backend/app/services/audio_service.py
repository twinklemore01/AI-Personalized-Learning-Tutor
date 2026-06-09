import io
import os
import tempfile
import speech_recognition as sr
from gtts import gTTS

class AudioService:
    @staticmethod
    def text_to_speech(text: str, lang: str = "en") -> bytes:
        """
        Converts text to speech using gTTS and returns the raw MP3 bytes.
        """
        if not text:
            return b""
        
        # Clean text slightly to make TTS smooth
        clean_text = text.replace("**", "").replace("*", "").replace("`", "").strip()
        if not clean_text:
            return b""
            
        try:
            # Generate speech
            tts = gTTS(text=clean_text[:500], lang=lang)  # Cap at 500 chars for performance/safety
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            return fp.read()
        except Exception as e:
            print(f"TTS Error: {e}")
            return b""

    @staticmethod
    def transcribe_audio(audio_bytes: bytes) -> str:
        """
        Transcribes audio bytes into text using Google Speech Recognition (free, no API key needed).
        Accepts raw audio bytes (expected in WAV format).
        """
        if not audio_bytes or len(audio_bytes) == 0:
            return ""

        recognizer = sr.Recognizer()
        
        # Write bytes to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio_file:
            temp_audio_file.write(audio_bytes)
            temp_path = temp_audio_file.name

        try:
            # Load audio file using speech_recognition
            with sr.AudioFile(temp_path) as source:
                audio_data = recognizer.record(source)
            
            # Perform speech-to-text
            text = recognizer.recognize_google(audio_data)
            return text
        except sr.UnknownValueError:
            return "Could not understand the audio. Please try speaking more clearly."
        except sr.RequestError as e:
            return f"Speech recognition request error: {e}. Please type your query."
        except Exception as e:
            # Fallback for alternative formats if pydub is installed and file was not a clean WAV
            try:
                # Let's try converting using pydub if it was webm/mp3
                from pydub import AudioSegment
                
                converted_path = temp_path + "_converted.wav"
                # Load any audio format and convert to wav
                sound = AudioSegment.from_file(temp_path)
                sound.export(converted_path, format="wav")
                
                with sr.AudioFile(converted_path) as source:
                    audio_data = recognizer.record(source)
                
                text = recognizer.recognize_google(audio_data)
                
                # Cleanup converted file
                if os.path.exists(converted_path):
                    os.remove(converted_path)
                    
                return text
            except Exception as inner_e:
                print(f"STT Error: {inner_e}")
                return "Failed to transcribe audio. Please make sure ffmpeg/pydub is configured or enter text manually."
        finally:
            # Cleanup temporary file
            if os.path.exists(temp_path):
                os.remove(temp_path)

audio_service = AudioService()
