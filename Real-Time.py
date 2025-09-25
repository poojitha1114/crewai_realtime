"""
Real-Time Hebrew Customer Service Call System
Interactive system where users can ask questions and get Hebrew agent responses.
"""

import asyncio
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, Optional
import json

# For audio playback
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from dotenv import load_dotenv
from agents.nikud_agent import NikudAgent
from agents.tts_agent import TTSAgent
from agents.stt_agent import STTAgent
from agents.csr_agent import CSRAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RealTimeHebrewCSR:
    """Real-time Hebrew Customer Service Representative system."""
    
    def __init__(self):
        """Initialize the real-time system."""
        self.setup_services()
        self.conversation_history = []
        self.session_id = f"session_{int(time.time())}"
        self.last_intent = None
        self.conversation_context = {}  # Store conversation state
        
        # Ensure output directory exists
        Path("output").mkdir(exist_ok=True)
        
    def setup_services(self):
        """Setup all required services."""
        load_dotenv()
        
        logger.info("Initializing real-time Hebrew CSR system...")
        
        # Initialize agents with service URLs
        self.nikud_agent = NikudAgent(
            phonikud_url=os.getenv('PHONIKUD_URL', 'http://localhost:8000')
        )
        
        self.tts_agent = TTSAgent(
            chatterbox_url=os.getenv('CHATTERBOX_URL', 'http://localhost:8001')
        )
        
        self.stt_agent = STTAgent(
            whisper_url=os.getenv('WHISPER_URL', 'http://localhost:8002'),
            local_mode=os.getenv('WHISPER_LOCAL', 'true').lower() == 'true'
        )
        
        self.csr_agent = CSRAgent(
            model_config={
                'primary_model': os.getenv('PRIMARY_MODEL', 'gpt-4o-mini'),
                'temperature': float(os.getenv('TEMPERATURE', '0.7')),
                'max_tokens': int(os.getenv('MAX_TOKENS', '500'))
            }
        )
        
    def check_services(self) -> Dict[str, bool]:
        """Check if all required services are running."""
        services_status = {}
        
        try:
            # Check Phonikud service
            nikud_available = self.nikud_agent.is_service_available()
            services_status['phonikud'] = nikud_available
            
            # Check Chatterbox service  
            tts_available = self.tts_agent.is_service_available()
            services_status['chatterbox'] = tts_available
            
            # Check Whisper service (if using remote)
            if not self.stt_agent.local_mode:
                stt_available = self.stt_agent.is_service_available()
                services_status['whisper'] = stt_available
            else:
                services_status['whisper'] = True  # Local mode
                
        except Exception as e:
            logger.error(f"Service check failed: {e}")
            
        return services_status
    
    def print_service_status(self):
        """Print current service status."""
        print("\n" + "="*50)
        print("HEBREW CUSTOMER SERVICE - REAL-TIME SYSTEM")
        print("="*50)
        
        services = self.check_services()
        
        print("\nSERVICE STATUS:")
        for service, status in services.items():
            status_text = "✓ RUNNING" if status else "✗ NOT AVAILABLE"
            print(f"  {service.upper():12} {status_text}")
        
        # Show audio capabilities
        print("\nAUDIO CAPABILITIES:")
        audio_methods = []
        if PYGAME_AVAILABLE:
            audio_methods.append("pygame")
        if PYTTSX3_AVAILABLE:
            audio_methods.append("pyttsx3")
        audio_methods.extend(["winsound", "system player"])
        
        print(f"  PLAYBACK:     {', '.join(audio_methods)}")
        if not PYGAME_AVAILABLE:
            print("  NOTE:         Install pygame for better audio: pip install pygame")
            
        all_running = all(services.values())
        
        if not all_running:
            print("\n⚠️  WARNING: Some services are not running!")
            print("Please ensure the following services are started:")
            if not services.get('phonikud', True):
                print("  - Phonikud: python -m phonikud.server --port 8000")
            if not services.get('chatterbox', True):
                print("  - Chatterbox: python -m chatterbox.server --port 8001")
            if not services.get('whisper', True):
                print("  - Whisper: python -m whisper.server --port 8002")
            print()
            
        return all_running
    
    def process_user_input(self, user_input: str) -> Dict:
        """Process user input with intent detection and generate contextual Hebrew CSR response."""
        try:
            turn_number = len(self.conversation_history) + 1
            logger.info(f"Processing turn {turn_number}: {user_input[:50]}...")
            
            # Detect intent from user input
            intent = self.detect_intent(user_input)
            logger.info(f"Detected intent: {intent}")
            
            # Generate contextual response based on intent
            csr_text = self.generate_contextual_response(user_input, intent)
            
            # Store last intent for context
            self.last_intent = intent
            
            # Add nikud to Hebrew text
            nikud_result = self.nikud_agent.add_nikud(csr_text)
            
            # Generate speech
            tts_response = self.tts_agent.synthesize_speech(
                text=nikud_result.nikud_text,
                voice="hebrew_female",
                speaker="csr",
                turn=turn_number
            )
            
            # Store conversation
            conversation_entry = {
                'turn': turn_number,
                'timestamp': time.time(),
                'user_input': user_input,
                'intent': intent,
                'csr_text': csr_text,
                'csr_nikud': nikud_result.nikud_text,
                'audio_file': tts_response.audio_file_path if tts_response.success else None,
                'tokens_used': 0  # Intent-based responses don't use LLM tokens
            }
            
            self.conversation_history.append(conversation_entry)
            
            logger.info(f"Generated response for intent '{intent}': {csr_text[:50]}...")
            
            return {
                'success': True,
                'turn': turn_number,
                'intent': intent,
                'csr_text': csr_text,
                'csr_nikud': nikud_result.nikud_text,
                'audio_file': tts_response.audio_file_path if tts_response.success else None,
                'audio_success': tts_response.success,
                'tokens_used': 0
            }
            
        except Exception as e:
            logger.error(f"Error processing user input: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_conversation_context(self, max_turns: int = 3) -> str:
        """Get recent conversation context."""
        if not self.conversation_history:
            return ""
            
        recent_history = self.conversation_history[-max_turns:]
        context_parts = []
        
        for entry in recent_history:
            context_parts.append(f"User: {entry['user_input']}")
            context_parts.append(f"CSR: {entry['csr_text']}")
            
        return "\n".join(context_parts)
    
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
        cancel_keywords = ['בטל', 'ביטול', 'לבטל', 'מבטל', 'ביטלתי', 'לבטל את', 'המנוי', 'מנוי', 'לסגור', 'להפסיק']
        if any(keyword in user_text_lower for keyword in cancel_keywords):
            return "cancel_subscription"
        
        # Check account status intent
        status_keywords = ['סטטוס', 'מצב', 'חשבון', 'מידע', 'פרטים', 'מה המצב', 'איך החשבון', 'בדיקה']
        if any(keyword in user_text_lower for keyword in status_keywords):
            return "check_status"
        
        # Request help intent
        help_keywords = ['עזרה', 'לעזור', 'בעיה', 'תמיכה', 'לא יודע', 'לא מבין', 'קושי', 'בעיות']
        if any(keyword in user_text_lower for keyword in help_keywords):
            return "request_help"
        
        # Greeting intent
        greeting_keywords = ['שלום', 'היי', 'בוקר טוב', 'ערב טוב', 'אהלן', 'שלום לך']
        if any(keyword in user_text_lower for keyword in greeting_keywords):
            return "greeting"
        
        # Confirmation intent
        confirm_keywords = ['כן', 'נכון', 'בסדר', 'אוקיי', 'בוודאי', 'בטח', 'אני מסכים', 'בצע']
        if any(keyword in user_text_lower for keyword in confirm_keywords):
            return "confirm"
        
        # Negative/decline intent
        decline_keywords = ['לא', 'לא רוצה', 'לא צריך', 'תודה לא', 'לא מעוניין', 'בטל זאת']
        if any(keyword in user_text_lower for keyword in decline_keywords):
            return "decline"
        
        # Complaint/problem intent
        complaint_keywords = ['תלונה', 'לא מרוצה', 'לא עובד', 'לא טוב', 'רע', 'גרוע', 'כועס']
        if any(keyword in user_text_lower for keyword in complaint_keywords):
            return "complaint"
        
        # Thank you / goodbye intent
        goodbye_keywords = ['תודה', 'תודה רבה', 'להתראות', 'יום טוב', 'בי', 'סיום']
        if any(keyword in user_text_lower for keyword in goodbye_keywords):
            return "goodbye"
        
        return "unclear"

    def generate_contextual_response(self, user_text: str, intent: str) -> str:
        """
        Generate contextual Hebrew response based on detected intent and conversation history.
        
        Args:
            user_text: User's original text
            intent: Detected intent
            
        Returns:
            Appropriate Hebrew response
        """
        # Check if this is the first interaction (no previous agent responses)
        is_first_interaction = len([entry for entry in self.conversation_history if entry.get('csr_text')]) == 0
        
        # Handle different intents with context awareness
        if intent == "cancel_subscription":
            if not self.conversation_context.get('cancellation_requested'):
                self.conversation_context['cancellation_requested'] = True
                if is_first_interaction:
                    return "שלום! הבנתי שאתה רוצה לבטל את המנוי. האם אתה בטוח שברצונך להמשיך עם הביטול?"
                else:
                    return "הבנתי שאתה רוצה לבטל את המנוי. האם אתה בטוח שברצונך להמשיך עם הביטול?"
            else:
                return "הבקשה שלך לביטול המנוי נקלטה. האם תרצה שאבצע זאת עכשיו?"
        
        elif intent == "confirm":
            if self.last_intent == "cancel_subscription" or self.conversation_context.get('cancellation_requested'):
                self.conversation_context['cancellation_confirmed'] = True
                return "המנוי בוטל בהצלחה. תקבל אישור במייל תוך 24 שעות. יש עוד משהו שאני יכול לעזור בו?"
            elif self.conversation_context.get('account_check_offered'):
                return "מצוין! אני בודק את פרטי החשבון שלך כעת. החשבון שלך פעיל ותקין. יש שאלות נוספות?"
            else:
                return "תודה על האישור. איך אני יכול לעזור לך עוד?"
        
        elif intent == "decline":
            if self.conversation_context.get('cancellation_requested'):
                self.conversation_context['cancellation_requested'] = False
                return "בסדר, המנוי יישאר פעיל. יש משהו אחר שאני יכול לעזור בו?"
            else:
                return "בסדר, לא בעיה. יש משהו אחר שאני יכול לעזור בו?"
        
        elif intent == "check_status":
            self.conversation_context['account_check_offered'] = True
            if is_first_interaction:
                return "שלום! אני בודק את מצב החשבון שלך. החשבון פעיל, התשלום עדכני, ואין בעיות טכניות. האם תרצה פרטים נוספים?"
            else:
                return "אני בודק את מצב החשבון שלך. החשבון פעיל, התשלום עדכני, ואין בעיות טכניות. האם תרצה פרטים נוספים?"
        
        elif intent == "request_help":
            if is_first_interaction:
                return "שלום! אני כאן לעזור לך! אנא ספר לי בפירוט מה הבעיה או מה אתה צריך, ואני אעשה הכל כדי לפתור זאת."
            else:
                return "אני כאן לעזור לך! אנא ספר לי בפירוט מה הבעיה או מה אתה צריך, ואני אעשה הכל כדי לפתור זאת."
        
        elif intent == "complaint":
            return "אני מצטער לשמוע על הבעיה. אני רוצה לעזור לפתור את זה. אנא ספר לי יותר פרטים על מה שקרה."
        
        elif intent == "greeting":
            # Context-aware greeting
            if len(self.conversation_history) == 0:
                return "שלום וברוכים הבאים לשירות הלקוחות! איך אני יכול לעזור לך היום?"
            else:
                return "שלום! איך אני יכול לעזור לך עוד?"
        
        elif intent == "goodbye":
            return "תודה רבה על הפנייה! אם יש לך שאלות נוספות בעתיד, אל תהסס לפנות אלינו. יום טוב!"
        
        else:  # unclear intent
            # Try to be helpful even with unclear input
            if is_first_interaction:
                return "שלום! לא הבנתי בדיוק את הבקשה שלך. איך אני יכול לעזור לך היום? אני יכול לעזור עם ביטול מנוי, בדיקת חשבון, או כל שאלה אחרת."
            else:
                return "לא הבנתי בדיוק מה אתה מבקש. אתה יכול לנסח זאת אחרת? אני כאן לעזור עם ביטול מנוי, בדיקת חשבון, או כל בעיה אחרת."

    def play_audio_response(self, audio_file_path: str) -> bool:
        """Play audio response using multiple methods for better compatibility."""
        if not audio_file_path or not os.path.exists(audio_file_path):
            logger.warning(f"Audio file not found: {audio_file_path}")
            return False
            
        logger.info(f"🔊 Attempting to play audio: {Path(audio_file_path).name}")
        
        # Method 1: Try pygame (most reliable)
        if PYGAME_AVAILABLE:
            try:
                if not hasattr(self, '_pygame_initialized'):
                    pygame.mixer.init()
                    self._pygame_initialized = True
                    logger.info("✓ Pygame mixer initialized")
                
                pygame.mixer.music.load(audio_file_path)
                pygame.mixer.music.play()
                
                # Wait for playback to complete
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                
                logger.info("✅ Audio played successfully with pygame")
                return True
                
            except Exception as e:
                logger.warning(f"Pygame audio failed: {e}")
        
        # Method 2: Try Windows winsound (for WAV files)
        try:
            import winsound
            if audio_file_path.lower().endswith('.wav'):
                logger.info("Trying Windows winsound...")
                winsound.PlaySound(audio_file_path, winsound.SND_FILENAME)
                logger.info("✅ Audio played successfully with winsound")
                return True
        except Exception as e:
            logger.warning(f"Winsound audio failed: {e}")
        
        # Method 3: Try system default player (original method)
        try:
            logger.info("Trying system default player...")
            if os.name == 'nt':  # Windows
                os.system(f'start "" "{audio_file_path}"')
            else:  # Unix-like
                os.system(f'xdg-open "{audio_file_path}"')
            logger.info("✅ Audio opened with system default player")
            return True
        except Exception as e:
            logger.warning(f"System player failed: {e}")
        
        # Method 4: Try pyttsx3 to read the text instead
        if PYTTSX3_AVAILABLE:
            try:
                logger.info("Fallback: Using pyttsx3 to speak text...")
                # Extract text from conversation history
                if self.conversation_history:
                    last_response = self.conversation_history[-1]['csr_text']
                    engine = pyttsx3.init()
                    engine.setProperty('rate', 150)
                    engine.setProperty('volume', 1.0)
                    engine.say(last_response)
                    engine.runAndWait()
                    logger.info("✅ Text spoken with pyttsx3 fallback")
                    return True
            except Exception as e:
                logger.warning(f"pyttsx3 fallback failed: {e}")
        
        logger.error("❌ All audio playback methods failed")
        return False
    
    def save_session(self):
        """Save conversation session to file."""
        try:
            session_data = {
                'session_id': self.session_id,
                'start_time': self.conversation_history[0]['timestamp'] if self.conversation_history else time.time(),
                'end_time': time.time(),
                'total_turns': len(self.conversation_history),
                'total_tokens': sum(entry.get('tokens_used', 0) for entry in self.conversation_history),
                'conversation': self.conversation_history
            }
            
            session_file = Path("output") / f"realtime_session_{self.session_id}.json"
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Session saved: {session_file}")
            return str(session_file)
            
        except Exception as e:
            logger.error(f"Failed to save session: {e}")
            return None
    
    def run_interactive_session(self):
        """Run interactive Q&A session."""
        self.print_service_status()
        
        print("\n🎯 INTERACTIVE HEBREW CUSTOMER SERVICE")
        print("="*50)
        print("Type your questions/requests and get Hebrew CSR responses!")
        print("Commands:")
        print("  'quit' or 'exit' - End session")
        print("  'status' - Check service status")
        print("  'history' - Show conversation history")
        print("="*50)
        
        last_audio_file = None
        
        try:
            while True:
                print(f"\n[Turn {len(self.conversation_history) + 1}]")
                user_input = input("You: ").strip()
                
                # Check for exit commands (both English and Hebrew)
                exit_commands = ['quit', 'exit', 'bye', 'goodbye', 'stop', 'end', 'finish',
                               'יציאה', 'להתראות', 'סיום', 'עצור', 'תודה ולהתראות', 'בי']
                if any(cmd in user_input.lower().strip() for cmd in exit_commands):
                    print("👋 Ending session...")
                    break
                elif user_input.lower() == 'status':
                    self.print_service_status()
                    continue
                elif user_input.lower() == 'history':
                    self.show_conversation_history()
                    continue
                elif not user_input:
                    continue
                
                print("🤖 Processing your request...")
                
                # Process input and get response
                result = self.process_user_input(user_input)
                
                if result['success']:
                    print(f"\nCSR Response:")
                    print(f"Intent: {result['intent']}")
                    print(f"Hebrew: {result['csr_text']}")
                    if result['csr_nikud'] != result['csr_text']:
                        print(f"Nikud:  {result['csr_nikud']}")
                    
                    print(f"Tokens: {result['tokens_used']}")
                    
                    # Handle audio (generation only, no playback)
                    if result['audio_success'] and result['audio_file']:
                        last_audio_file = result['audio_file']
                        print(f"💾 Audio file saved: {Path(result['audio_file']).name}")
                        print("   (Audio playback disabled - focusing on text conversation)")
                    else:
                        print("⚠️  Audio generation failed")
                        
                else:
                    print(f"❌ Error: {result['error']}")
                    
        except KeyboardInterrupt:
            print("\n\n⚠️  Session interrupted by user")
        except Exception as e:
            print(f"\n❌ Session error: {e}")
            logger.error(f"Interactive session error: {e}")
        
        # Save session before exit
        print(f"\n📊 SESSION SUMMARY")
        print(f"Total turns: {len(self.conversation_history)}")
        print(f"Total tokens: {sum(entry.get('tokens_used', 0) for entry in self.conversation_history)}")
        
        session_file = self.save_session()
        if session_file:
            print(f"Session saved: {Path(session_file).name}")
        
        print("\n👋 Thank you for using Hebrew Customer Service!")
    
    def show_conversation_history(self):
        """Display conversation history."""
        if not self.conversation_history:
            print("No conversation history yet.")
            return
            
        print(f"\n📋 CONVERSATION HISTORY (Session: {self.session_id})")
        print("-" * 50)
        
        for entry in self.conversation_history:
            print(f"\n[Turn {entry['turn']}]")
            print(f"You: {entry['user_input']}")
            print(f"CSR: {entry['csr_text']}")
            if entry.get('audio_file'):
                print(f"🔊 Audio: {Path(entry['audio_file']).name}")

def main():
    """Main function to run real-time system."""
    try:
        # Initialize system
        system = RealTimeHebrewCSR()
        
        # Run interactive session
        system.run_interactive_session()
        
    except Exception as e:
        print(f"❌ System startup failed: {e}")
        logger.error(f"System startup failed: {e}")

if __name__ == "__main__":
    main()