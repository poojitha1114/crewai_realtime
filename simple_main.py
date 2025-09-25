"""
Simplified main script to generate test audio files for the conversation audio merger.
Creates sample Hebrew conversation audio files that can be merged.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_test_audio_files():
    """Create test audio files to simulate a conversation."""
    
    # Ensure output directory exists
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # Create conversation directory
    conversation_id = f"conv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    conv_dir = output_dir / conversation_id
    conv_dir.mkdir(exist_ok=True)
    
    logger.info(f"Creating test conversation: {conversation_id}")
    
    # Sample Hebrew texts for conversation
    client_texts = [
        "שלום, אני רוצה לבטל את המנוי שלי לטלוויזיה",
        "כן, אני בטוח שאני רוצה לבטל",
        "למה זה כל כך מסובך? אני פשוט רוצה לבטל",
        "בסדר, תודה על העזרה"
    ]
    
    csr_texts = [
        "שלום! איך אני יכול לעזור לך היום?",
        "אני מבין שאתה רוצה לבטל. האם אתה בטוח? יש לנו הצעות מיוחדות",
        "אני מצטער על הבלבול. בואו נסדר את זה עכשיו",
        "בוטל בהצלחה. תודה שפנית אלינו"
    ]
    
    # Generate test audio files using gTTS (Google Text-to-Speech)
    try:
        from gtts import gTTS
        
        for turn in range(1, len(client_texts) + 1):
            # Client audio
            client_text = client_texts[turn - 1]
            client_tts = gTTS(text=client_text, lang='iw', slow=False)  # 'iw' for Hebrew
            client_file = conv_dir / f"client_turn_{turn:02d}.wav"
            
            # Save as mp3 first, then convert to wav (gTTS limitation)
            temp_mp3 = conv_dir / f"client_turn_{turn:02d}.mp3"
            client_tts.save(str(temp_mp3))
            
            # Convert mp3 to wav using simple method
            try:
                import pydub
                audio = pydub.AudioSegment.from_mp3(str(temp_mp3))
                audio.export(str(client_file), format="wav")
                temp_mp3.unlink()  # Remove temp mp3
                logger.info(f"Created client audio: {client_file.name}")
            except ImportError:
                # If pydub not available, just rename mp3 to wav (not ideal but works for testing)
                temp_mp3.rename(client_file.with_suffix('.mp3'))
                logger.info(f"Created client audio (mp3): {client_file.with_suffix('.mp3').name}")
            
            # CSR audio
            if turn <= len(csr_texts):
                csr_text = csr_texts[turn - 1]
                csr_tts = gTTS(text=csr_text, lang='iw', slow=False)
                csr_file = conv_dir / f"csr_turn_{turn:02d}.wav"
                
                temp_mp3 = conv_dir / f"csr_turn_{turn:02d}.mp3"
                csr_tts.save(str(temp_mp3))
                
                try:
                    import pydub
                    audio = pydub.AudioSegment.from_mp3(str(temp_mp3))
                    audio.export(str(csr_file), format="wav")
                    temp_mp3.unlink()
                    logger.info(f"Created CSR audio: {csr_file.name}")
                except ImportError:
                    temp_mp3.rename(csr_file.with_suffix('.mp3'))
                    logger.info(f"Created CSR audio (mp3): {csr_file.with_suffix('.mp3').name}")
            
            time.sleep(0.5)  # Small delay between requests
        
        logger.info(f"Test conversation created in: {conv_dir}")
        return str(conv_dir)
        
    except ImportError:
        logger.error("gTTS not available. Install with: pip install gtts")
        
        # Create dummy audio files for testing
        logger.info("Creating dummy audio files for testing...")
        for turn in range(1, 5):
            # Create empty wav files
            client_file = conv_dir / f"client_turn_{turn:02d}.wav"
            csr_file = conv_dir / f"csr_turn_{turn:02d}.wav"
            
            # Create minimal WAV file headers (44 bytes)
            wav_header = b'RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00'
            
            with open(client_file, 'wb') as f:
                f.write(wav_header)
            with open(csr_file, 'wb') as f:
                f.write(wav_header)
                
            logger.info(f"Created dummy audio files for turn {turn}")
        
        logger.info(f"Dummy conversation created in: {conv_dir}")
        return str(conv_dir)

def run_audio_merger():
    """Run the conversation audio merger on the generated files."""
    try:
        from utils.conversation_audio_merger import merge_latest_conversation
        
        print("\nMerging conversation audio...")
        result = merge_latest_conversation()
        
        print(f"[SUCCESS] Complete conversation audio created: {Path(result['merged_audio']).name}")
        print(f"[FILE] Location: {result['merged_audio']}")
        print(f"[SUMMARY] {result['summary']}")
        
        return result['merged_audio']
        
    except Exception as e:
        print(f"[ERROR] Audio merging failed: {e}")
        logger.error(f"Audio merging failed: {e}")
        return None

if __name__ == "__main__":
    logger.info("Starting simplified Hebrew conversation audio generation")
    
    try:
        # Create test audio files
        conversation_dir = create_test_audio_files()
        print(f"\n[SUCCESS] Test conversation audio files created in: {Path(conversation_dir).name}")
        
        # Run audio merger
        merged_file = run_audio_merger()
        
        if merged_file:
            print(f"\n[COMPLETE] Full conversation audio available: {Path(merged_file).name}")
        else:
            print(f"\n[INFO] Individual audio files available in: {Path(conversation_dir).name}")
            
    except Exception as e:
        logger.error(f"Script execution failed: {e}")
        print(f"[ERROR] Script execution failed: {e}")
