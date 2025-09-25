#!/usr/bin/env python3
"""
Local Real-Time Customer Care Bot
Simulates a real-time CSR call using microphone input and speaker output.
Integrates with the existing Hebrew customer service simulation system.
"""

import os
import sys
import logging
import time
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent))

# Speech Recognition and TTS imports
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    print("Warning: speech_recognition not available. Install with: pip install SpeechRecognition pyaudio")

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False
    print("Warning: pyttsx3 not available. Install with: pip install pyttsx3")

# For playing audio files
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    print("Warning: pygame not available. Install with: pip install pygame")

# OpenAI Whisper API disabled - using Google Speech Recognition only
# try:
#     import openai
#     OPENAI_AVAILABLE = True
# except ImportError:
#     OPENAI_AVAILABLE = False
OPENAI_AVAILABLE = False

# Import existing agents and orchestrator
from agents.csr_agent import CSRAgent
from agents.nikud_agent import NikudAgent
from agents.tts_agent import TTSAgent
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LocalCallBot:
    """Local real-time customer care bot using microphone and speakers."""
    
    def __init__(self):
        """Initialize the local call bot."""
        self.recognizer = None
        self.microphone = None
        self.tts_engine = None
        self.csr_agent = None
        self.nikud_agent = None
        self.tts_agent = None
        self.conversation_history = []
        self.turn_counter = 0
        self.last_intent = None
        
        # Initialize components
        self._initialize_stt()
        self._initialize_tts()
        self._initialize_agents()
        self._initialize_audio_player()
    
    def _initialize_stt(self):
        """Initialize Speech-to-Text components."""
        if not SPEECH_RECOGNITION_AVAILABLE:
            logger.error("Speech recognition not available. Please install: pip install SpeechRecognition pyaudio")
            return
        
        try:
            self.recognizer = sr.Recognizer()
            self.microphone = sr.Microphone()
            
            # Adjust for ambient noise
            logger.info("Adjusting for ambient noise... Please be quiet for a moment.")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
            
            logger.info("✓ Speech recognition initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize speech recognition: {e}")
            self.recognizer = None
            self.microphone = None
    
    def _initialize_tts(self):
        """Initialize Text-to-Speech engine."""
        if not PYTTSX3_AVAILABLE:
            logger.error("pyttsx3 not available. Please install: pip install pyttsx3")
            return
        
        try:
            self.tts_engine = pyttsx3.init()
            
            # Configure TTS settings
            voices = self.tts_engine.getProperty('voices')
            logger.info(f"Available voices: {len(voices) if voices else 0}")
            
            if voices:
                # List available voices for debugging
                for i, voice in enumerate(voices):
                    logger.info(f"Voice {i}: {voice.name} - {voice.id}")
                
                # Try to find a voice that can handle Hebrew or international text
                selected_voice = voices[0]  # Default to first voice
                
                # Look for voices that might handle Hebrew better
                for voice in voices:
                    voice_name = voice.name.lower()
                    # Prefer voices that mention Hebrew, international, or multilingual
                    if any(keyword in voice_name for keyword in ['hebrew', 'international', 'multilingual', 'world']):
                        selected_voice = voice
                        logger.info(f"Found Hebrew-capable voice: {voice.name}")
                        break
                    # Prefer female voices as secondary choice
                    elif any(keyword in voice_name for keyword in ['female', 'woman', 'zira', 'hazel']):
                        selected_voice = voice
                
                self.tts_engine.setProperty('voice', selected_voice.id)
                logger.info(f"Selected voice: {selected_voice.name}")
            
            # Set speech rate and volume
            self.tts_engine.setProperty('rate', 150)  # Slower for better clarity
            self.tts_engine.setProperty('volume', 1.0)  # Maximum volume
            
            logger.info("✓ Text-to-speech initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS: {e}")
            self.tts_engine = None
    
    def _initialize_agents(self):
        """Initialize the conversation agents."""
        try:
            # Initialize agents with mock server URLs
            self.nikud_agent = NikudAgent("http://localhost:8000")
            self.tts_agent = TTSAgent("http://localhost:8001")
            
            # Initialize CSR agent
            self.csr_agent = CSRAgent(
                model_config={
                    'primary_model': 'gpt-4o-mini',
                    'fallback_models': ['gpt-3.5-turbo'],
                    'temperature': 0.7,
                    'max_tokens': 500
                }
            )
            
            logger.info("✓ Conversation agents initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize agents: {e}")
            raise
    
    def _initialize_audio_player(self):
        """Initialize audio player for playing generated audio files."""
        if not PYGAME_AVAILABLE:
            logger.warning("pygame not available. Audio files will be generated but not played automatically.")
            return
        
        try:
            pygame.mixer.init()
            logger.info("✓ Audio player initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize audio player: {e}")
    
    def play_audio_file(self, audio_file_path: str):
        """
        Play an audio file using pygame.
        
        Args:
            audio_file_path: Path to the audio file to play
        """
        if not PYGAME_AVAILABLE:
            logger.warning("pygame not available, cannot play audio file")
            return
        
        try:
            if not os.path.exists(audio_file_path):
                logger.error(f"Audio file not found: {audio_file_path}")
                return
            
            pygame.mixer.music.load(audio_file_path)
            pygame.mixer.music.play()
            
            # Wait for the audio to finish playing
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)
                
            logger.info(f"✓ Played audio file: {os.path.basename(audio_file_path)}")
            
        except Exception as e:
            logger.error(f"Failed to play audio file {audio_file_path}: {e}")
            # Fallback to pyttsx3 if available
            if self.tts_engine:
                logger.info("Falling back to pyttsx3 for speech output")
                return False
            return False
        
        return True
    
    def listen_and_transcribe(self) -> Optional[str]:
        """
        Listen from microphone and transcribe speech to text.
        
        Returns:
            Transcribed text or None if failed
        """
        if not self.recognizer or not self.microphone:
            logger.error("Speech recognition not available")
            return None
        
        try:
            print("\n🎤 Listening... (you have 30 seconds to speak)")
            
            # Listen for audio with 30-second timeout as specified
            with self.microphone as source:
                # Wait up to 30 seconds for speech to start, then allow up to 10 seconds for complete phrase
                audio = self.recognizer.listen(source, timeout=30, phrase_time_limit=10)
            
            print("🔄 Processing speech...")
            
            # Use Google Speech Recognition (OpenAI Whisper API disabled)
            try:
                # Try Hebrew first
                text = self.recognizer.recognize_google(audio, language="he-IL")
                logger.info(f"Google STT (Hebrew): {text}")
                return text.strip()
            except sr.UnknownValueError:
                # Try English as fallback
                try:
                    text = self.recognizer.recognize_google(audio, language="en-US")
                    logger.info(f"Google STT (English): {text}")
                    return text.strip()
                except sr.UnknownValueError:
                    print("❌ Could not understand audio")
                    return None
            except sr.RequestError as e:
                logger.error(f"Google STT service error: {e}")
                return None
                
        except sr.WaitTimeoutError:
            print("⏰ No response detected. Please try again later.")
            return "TIMEOUT"  # Special return value to indicate timeout
        except Exception as e:
            logger.error(f"Speech recognition error: {e}")
            return None
    
    def speak_text(self, text: str):
        """
        Speak text immediately using pyttsx3 for real-time conversation.
        
        Args:
            text: Text to speak
        """
        print(f"\n🤖 Agent says: {text}")
        
        # Use pyttsx3 for immediate real-time speech output
        if self.tts_engine:
            try:
                logger.info(f"🔊 Attempting to speak: '{text[:50]}...'")
                
                # Clear any previous speech
                self.tts_engine.stop()
                
                # For Hebrew text, we might need to adjust settings
                if any(ord(char) > 127 for char in text):  # Contains non-ASCII (Hebrew) characters
                    logger.info("Detected Hebrew text, adjusting TTS settings...")
                    # Slower rate for Hebrew pronunciation
                    self.tts_engine.setProperty('rate', 120)
                else:
                    self.tts_engine.setProperty('rate', 150)
                
                # Add the text to speak
                logger.info("Adding text to TTS queue...")
                self.tts_engine.say(text)
                
                # Wait for speech to complete
                logger.info("🎵 Starting TTS playback...")
                self.tts_engine.runAndWait()
                logger.info("✅ TTS playback completed successfully")
                
            except Exception as e:
                logger.error(f"❌ Real-time TTS error: {e}")
                print("(TTS failed, showing text only)")
                
                # Try alternative approach for Hebrew
                try:
                    logger.info("🔄 Attempting TTS recovery for Hebrew...")
                    
                    # Reinitialize engine
                    self.tts_engine = pyttsx3.init()
                    
                    # Set basic properties
                    self.tts_engine.setProperty('rate', 120)
                    self.tts_engine.setProperty('volume', 1.0)
                    
                    # Try speaking again
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                    logger.info("✅ TTS recovery successful")
                    
                except Exception as e2:
                    logger.error(f"❌ TTS recovery failed: {e2}")
                    print("(TTS completely failed - Hebrew text may not be supported)")
                    
                    # Last resort: try Windows SAPI directly
                    try:
                        logger.info("🔄 Trying Windows SAPI directly...")
                        self._windows_sapi_speak(text)
                        logger.info("✅ Windows SAPI successful")
                    except Exception as e3:
                        logger.error(f"❌ All TTS methods failed: {e3}")
                        print("(All TTS methods failed - check Windows audio settings)")
        else:
            logger.warning("❌ TTS engine not available, text only")
            print("(No TTS engine - install pyttsx3 or check audio drivers)")
    
    def _windows_sapi_speak(self, text: str):
        """
        Alternative TTS method using Windows SAPI directly via COM.
        This bypasses pyttsx3 and uses Windows TTS directly.
        """
        try:
            import win32com.client
            
            logger.info("Initializing Windows SAPI directly...")
            sapi = win32com.client.Dispatch("SAPI.SpVoice")
            
            # Set volume to maximum
            sapi.Volume = 100
            
            # Set rate (0-10, where 0 is slowest)
            sapi.Rate = 0  # Slow for Hebrew
            
            logger.info(f"Speaking via Windows SAPI: '{text[:30]}...'")
            sapi.Speak(text)
            
        except ImportError:
            logger.error("pywin32 not available for Windows SAPI")
            raise Exception("pywin32 required for Windows SAPI")
        except Exception as e:
            logger.error(f"Windows SAPI failed: {e}")
            raise
    
    def generate_audio_file_async(self, text: str):
        """
        Optionally generate audio file in background (non-blocking for real-time flow).
        This can be used to save conversation audio without blocking the conversation.
        
        Args:
            text: Text to generate audio for
        """
        if not self.tts_agent:
            return
            
        try:
            self.turn_counter += 1
            
            # Generate audio file in background (for record keeping)
            tts_response = self.tts_agent.synthesize_speech(
                text=text,
                voice="hebrew_female",
                speaker="csr",
                turn=self.turn_counter,
                use_fallback=True
            )
            
            if tts_response.success and tts_response.audio_file_path:
                logger.info(f"✓ Background audio file saved: {os.path.basename(tts_response.audio_file_path)}")
            else:
                logger.debug(f"Background audio generation failed: {tts_response.error_message}")
                
        except Exception as e:
            logger.debug(f"Background audio generation error: {e}")
    
    def detect_intent(self, user_text: str) -> str:
        """
        Detect the intent of the user's request in Hebrew.
        
        Args:
            user_text: User's transcribed speech in Hebrew
            
        Returns:
            Detected intent
        """
        user_text_lower = user_text.lower()
        
        # Cancel subscription intent
        cancel_keywords = ['בטל', 'ביטול', 'לבטל', 'מבטל', 'ביטלתי', 'לבטל את', 'המנוי', 'מנוי']
        if any(keyword in user_text_lower for keyword in cancel_keywords):
            return "cancel_subscription"
        
        # Check account status intent
        status_keywords = ['סטטוס', 'מצב', 'חשבון', 'מידע', 'פרטים', 'מה המצב']
        if any(keyword in user_text_lower for keyword in status_keywords):
            return "check_status"
        
        # Request help intent
        help_keywords = ['עזרה', 'לעזור', 'בעיה', 'תמיכה', 'לא יודע', 'לא מבין']
        if any(keyword in user_text_lower for keyword in help_keywords):
            return "request_help"
        
        # Greeting intent
        greeting_keywords = ['שלום', 'היי', 'בוקר טוב', 'ערב טוב', 'אהלן']
        if any(keyword in user_text_lower for keyword in greeting_keywords):
            return "greeting"
        
        # Confirmation intent
        confirm_keywords = ['כן', 'נכון', 'בסדר', 'אוקיי', 'בוודאי', 'בטח']
        if any(keyword in user_text_lower for keyword in confirm_keywords):
            return "confirm"
        
        # Negative/decline intent
        decline_keywords = ['לא', 'לא רוצה', 'לא צריך', 'תודה לא']
        if any(keyword in user_text_lower for keyword in decline_keywords):
            return "decline"
        
        return "unclear"

    def generate_contextual_response(self, user_text: str, intent: str) -> str:
        """
        Generate contextual Hebrew response based on detected intent.
        
        Args:
            user_text: User's original text
            intent: Detected intent
            
        Returns:
            Appropriate Hebrew response
        """
        # Check if this is the first interaction (no previous agent responses)
        is_first_interaction = len([msg for msg in self.conversation_history if msg.get('role') == 'agent']) == 0
        
        if intent == "cancel_subscription":
            if is_first_interaction:
                return "שלום! הבנתי שאתה רוצה לבטל את המנוי. האם תרצה שאבצע זאת עכשיו?"
            else:
                return "הבקשה שלך לביטול המנוי נקלטה. האם תרצה שאבצע זאת עכשיו?"
        
        elif intent == "confirm":
            # If user confirms cancellation
            if hasattr(self, 'last_intent') and self.last_intent == "cancel_subscription":
                return "המנוי בוטל בהצלחה. תקבל אישור במייל. יש עוד משהו שאני יכול לעזור?"
            else:
                return "תודה על האישור. איך אני יכול לעזור עוד?"
        
        elif intent == "decline":
            return "בסדר, לא בעיה. יש משהו אחר שאני יכול לעזור בו?"
        
        elif intent == "check_status":
            if is_first_interaction:
                return "שלום! אני בודק את פרטי החשבון שלך. החשבון פעיל ותקין. יש שאלות נוספות?"
            else:
                return "אני בודק את פרטי החשבון שלך. החשבון פעיל ותקין. יש שאלות נוספות?"
        
        elif intent == "request_help":
            if is_first_interaction:
                return "שלום! אני כאן לעזור! ספר לי מה הבעיה ואני אעשה הכל כדי לפתור."
            else:
                return "אני כאן לעזור! ספר לי מה הבעיה ואני אעשה הכל כדי לפתור."
        
        elif intent == "greeting":
            # Always respond with full greeting when user greets first
            return "שלום! איך אני יכול לעזור לך היום?"
        
        else:  # unclear intent
            if is_first_interaction:
                return "שלום! לא הבנתי בדיוק את הבקשה. איך אני יכול לעזור לך היום?"
            else:
                return "לא הבנתי. אתם יכולים לחזור על זה?"

    def process_user_input(self, user_text: str) -> str:
        """
        Process user input with intent detection and contextual Hebrew responses.
        
        Args:
            user_text: User's transcribed speech
            
        Returns:
            Agent's contextual Hebrew response
        """
        try:
            # Add user input to conversation history
            self.conversation_history.append({"role": "user", "content": user_text})
            
            # Detect intent from user input
            intent = self.detect_intent(user_text)
            logger.info(f"Detected intent: {intent}")
            
            # Generate contextual response based on intent
            response_text = self.generate_contextual_response(user_text, intent)
            
            # Store last intent for context
            self.last_intent = intent
            
            # Add agent response to conversation history
            self.conversation_history.append({"role": "agent", "content": response_text})
            
            logger.info(f"Generated response for intent '{intent}': {response_text}")
            
            return response_text
            
        except Exception as e:
            logger.error(f"Error processing user input: {e}")
            return "אני מתנצל, אבל אני חווה קשיים טכניים. אנא נסו שוב."
    
    def run_conversation_loop(self):
        """Run the main conversation loop."""
        print("\n" + "="*60)
        print("🎯 LOCAL CUSTOMER CARE BOT")
        print("="*60)
        print("Welcome to the Hebrew Customer Service Simulation!")
        print("• Speak into your microphone to interact")
        print("• Say 'exit' or 'quit' to end the conversation")
        print("• Make sure your mock servers are running on ports 8000 and 8001")
        print("• Using Google Speech Recognition for STT (OpenAI Whisper disabled)")
        print("• Real-time TTS for immediate responses (no audio file delays)")
        print("="*60)
        
        # Check if required components are available
        if not self.recognizer:
            print("❌ Speech recognition not available. Please install required packages.")
            return
        
        if not self.csr_agent:
            print("❌ Conversation agents not available. Please check your setup.")
            return
        
        # Initial greeting in Hebrew
        greeting = "שלום! ברוכים הבאים לשירות הלקוחות. איך אני יכול לעזור לכם היום?"
        self.speak_text(greeting)
        
        conversation_active = True
        turn_count = 0
        consecutive_timeouts = 0
        max_timeouts = 2  # End conversation after 2 consecutive timeouts
        
        while conversation_active and turn_count < 20:  # Max 20 turns
            try:
                turn_count += 1
                print(f"\n--- Turn {turn_count} ---")
                
                # Listen to user (30-second timeout as specified)
                user_input = self.listen_and_transcribe()
                
                # Handle timeout case
                if user_input == "TIMEOUT":
                    consecutive_timeouts += 1
                    timeout_response = "לא זוהתה תגובה. אנא נסו שוב מאוחר יותר."
                    self.speak_text(timeout_response)
                    
                    if consecutive_timeouts >= max_timeouts:
                        print("\n⏰ Multiple timeouts detected. Ending conversation.")
                        farewell = "תודה רבה על הפנייה. יום טוב!"
                        self.speak_text(farewell)
                        break
                    continue
                
                # Handle no input or unclear audio
                if not user_input:
                    consecutive_timeouts += 1
                    clarification = "לא הבנתי. אתם יכולים לחזור על זה?"
                    self.speak_text(clarification)
                    continue
                
                # Reset timeout counter on successful input
                consecutive_timeouts = 0
                
                print(f"👤 You said: {user_input}")
                
                # Check for exit commands (both English and Hebrew)
                exit_commands = ['exit', 'quit', 'bye', 'goodbye', 'stop', 'end', 'finish', 
                               'יציאה', 'להתראות', 'סיום', 'עצור', 'תודה ולהתראות', 'בי']
                if any(cmd in user_input.lower().strip() for cmd in exit_commands):
                    print("\n👋 Ending conversation...")
                    farewell = "תודה רבה על הפנייה. יום טוב!"
                    self.speak_text(farewell)
                    break
                
                # Process input and get response (keep responses concise and conversational)
                agent_response = self.process_user_input(user_input)
                
                # Speak the response immediately (real-time)
                self.speak_text(agent_response)
                
                # Check if conversation ended naturally
                if any(phrase in agent_response.lower() for phrase in ["תודה רבה על הפנייה", "יום טוב", "להתראות", "תודה"]):
                    print("\n✅ Conversation completed successfully!")
                    break
                
            except KeyboardInterrupt:
                print("\n\n⏹️  Conversation interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error in conversation loop: {e}")
                print(f"❌ Error occurred: {e}")
                continue
        
        print("\n" + "="*60)
        print("📊 CONVERSATION SUMMARY")
        print("="*60)
        print(f"Total turns: {turn_count}")
        print(f"Messages exchanged: {len(self.conversation_history)}")
        
        # Count actual CSR responses (agent role messages)
        csr_responses = len([msg for msg in self.conversation_history if msg.get('role') == 'agent'])
        print(f"CSR responses: {csr_responses}")
        
        # Show intent summary if available
        if hasattr(self, 'last_intent') and self.last_intent:
            print(f"Last detected intent: {self.last_intent}")
        
        print("="*60)
        print("Thank you for using the Local Customer Care Bot!")

def check_dependencies():
    """Check if all required dependencies are available."""
    missing_deps = []
    optional_deps = []
    
    if not SPEECH_RECOGNITION_AVAILABLE:
        missing_deps.append("SpeechRecognition pyaudio")
    
    if not PYTTSX3_AVAILABLE:
        missing_deps.append("pyttsx3")
    
    # pygame is now truly optional since we use pyttsx3 for real-time TTS
    if not PYGAME_AVAILABLE:
        optional_deps.append("pygame (for background audio file playback)")
    
    if missing_deps:
        print("❌ Missing required dependencies:")
        for dep in missing_deps:
            print(f"   pip install {dep}")
        print("\nPlease install the missing packages and try again.")
        return False
    
    if optional_deps:
        print("⚠️  Missing optional dependencies (will use fallbacks):")
        for dep in optional_deps:
            print(f"   pip install {dep}")
        print()
    
    return True

def check_mock_servers():
    """Check if mock servers are running."""
    import requests
    
    servers = [
        ("Phonikud", "http://localhost:8000/health"),
        ("Chatterbox", "http://localhost:8001/health")
    ]
    
    all_running = True
    
    for name, url in servers:
        try:
            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                print(f"✅ {name} server is running")
            else:
                print(f"❌ {name} server returned status {response.status_code}")
                all_running = False
        except requests.exceptions.RequestException:
            print(f"❌ {name} server is not running at {url}")
            all_running = False
    
    return all_running

def test_windows_audio():
    """Test Windows audio system."""
    print("🔊 Testing Windows audio system...")
    
    try:
        import winsound
        print("Testing system beep...")
        winsound.Beep(1000, 500)  # 1000 Hz for 500ms
        print("✅ System beep test completed - did you hear it?")
        return True
    except Exception as e:
        print(f"❌ Windows audio test failed: {e}")
        return False

def test_tts():
    """Test TTS functionality independently."""
    print("🔊 Testing TTS functionality...")
    
    if not PYTTSX3_AVAILABLE:
        print("❌ pyttsx3 not available")
        return False
    
    try:
        # Test Windows audio first
        if not test_windows_audio():
            print("⚠️  Windows audio system may have issues")
        
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        
        print(f"Available voices: {len(voices) if voices else 0}")
        if voices:
            for i, voice in enumerate(voices[:5]):  # Show first 5 voices
                print(f"  {i}: {voice.name} - {voice.id}")
        
        # Test different TTS engines/drivers
        print("\n🔧 Testing different TTS drivers...")
        
        # Try SAPI5 driver specifically
        try:
            engine = pyttsx3.init('sapi5')
            print("✅ SAPI5 driver initialized")
        except:
            print("❌ SAPI5 driver failed")
            
        # Try default driver
        try:
            engine = pyttsx3.init()
            print("✅ Default driver initialized")
        except:
            print("❌ Default driver failed")
            return False
        
        # Test volume and rate settings
        print("\n🔧 Testing TTS settings...")
        engine.setProperty('volume', 1.0)
        engine.setProperty('rate', 200)  # Faster for testing
        
        print("Current TTS settings:")
        print(f"  Volume: {engine.getProperty('volume')}")
        print(f"  Rate: {engine.getProperty('rate')}")
        print(f"  Voice: {engine.getProperty('voice')}")
        
        # Test speech with user confirmation
        print("\n🎵 Testing speech output...")
        print("You should hear: 'Hello, this is a test'")
        engine.say("Hello, this is a test")
        engine.runAndWait()
        
        # Ask user if they heard it
        response = input("Did you hear the English test? (y/n): ").lower()
        if response != 'y':
            print("❌ English TTS not working")
            return False
        
        print("\nYou should hear: 'שלום, זה בדיקה'")
        engine.say("שלום, זה בדיקה")
        engine.runAndWait()
        
        response = input("Did you hear the Hebrew test? (y/n): ").lower()
        if response != 'y':
            print("⚠️  Hebrew TTS may not be working properly")
            print("This could be due to Windows TTS not supporting Hebrew")
        
        print("✅ TTS test completed")
        return True
        
    except Exception as e:
        print(f"❌ TTS test failed: {e}")
        return False

def main():
    """Main entry point."""
    print("🚀 Starting Local Customer Care Bot...")
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Test TTS first
    print("\nTesting TTS...")
    if not test_tts():
        print("⚠️  TTS test failed. Speech output may not work.")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            return
    
    # Check mock servers
    print("\nChecking mock servers...")
    if not check_mock_servers():
        print("\n⚠️  Some mock servers are not running.")
        print("Please start them with: python servers/phonikud_server.py & python servers/chatterbox_server.py")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            return
    
    try:
        # Initialize and run the bot
        bot = LocalCallBot()
        bot.run_conversation_loop()
        
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        print(f"❌ Failed to start bot: {e}")

if __name__ == "__main__":
    main()
