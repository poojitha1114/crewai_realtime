"""
TTSAgent: Text-to-Speech agent using Chatterbox service for Hebrew audio generation.
"""

import logging
import requests
import os
import time
import hashlib
from pathlib import Path
from typing import Optional, Dict, Union
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class TTSResponse(BaseModel):
    """Response from TTS processing."""
    text: str
    audio_file_path: str = ""
    voice: str = ""
    speaker: str = ""
    turn: int = 0
    duration: float = Field(default=0.0, description="Audio duration in seconds")
    file_size: int = Field(default=0, description="File size in bytes")
    processing_time: float = Field(default=0.0, description="Time taken in seconds")
    success: bool = Field(default=True)
    error_message: Optional[str] = None

class TTSAgent:
    """Agent for Hebrew text-to-speech using Chatterbox service."""
    
    def __init__(self, chatterbox_url: str = "http://localhost:8001", output_dir: str = "output"):
        """
        Initialize TTSAgent.
        
        Args:
            chatterbox_url: URL of the Chatterbox TTS service
            output_dir: Directory to save audio files
        """
        self.chatterbox_url = chatterbox_url.rstrip('/')
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.timeout = 60
        
        # Available voices for Hebrew
        self.hebrew_voices = {
            "hebrew_male": "he-IL-AvriNeural",
            "hebrew_female": "he-IL-HilaNeural",
            "male": "he-IL-AvriNeural", 
            "female": "he-IL-HilaNeural",
            "default": "he-IL-HilaNeural"
        }
        
        # Test connection on initialization
        if self.is_service_available():
            logger.info(f"TTSAgent initialized successfully with Chatterbox at {chatterbox_url}")
        else:
            logger.warning(f"TTSAgent initialized but Chatterbox service not available at {chatterbox_url}")
    
    def is_service_available(self) -> bool:
        """Check if Chatterbox TTS service is running and accessible."""
        try:
            response = self.session.get(f"{self.chatterbox_url}/health", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.debug(f"Chatterbox service check failed: {e}")
            return False
        except Exception as e:
            logger.debug(f"Unexpected error checking Chatterbox service: {e}")
            return False
    
    def synthesize_speech(
        self,
        text: str,
        voice: str = "hebrew_female",
        speaker: str = "agent",
        turn: int = 0,
        language: str = "he-IL",
        speed: float = 1.0,
        use_fallback: bool = True
    ) -> TTSResponse:
        """
        Convert Hebrew text to speech using Chatterbox service.
        
        Args:
            text: Hebrew text to convert to speech
            voice: Voice type to use (hebrew_male, hebrew_female, etc.)
            speaker: Speaker identifier (client, csr, agent)
            turn: Turn number for filename generation
            language: Language code (default: he-IL for Hebrew)
            speed: Speech speed multiplier (0.5-2.0)
            use_fallback: Whether to create placeholder file if service fails
            
        Returns:
            TTSResponse with audio file path and metadata
        """
        if not text or not text.strip():
            return TTSResponse(
                text=text,
                success=False,
                error_message="Empty text provided"
            )
        
        start_time = time.time()
        
        # Generate unique filename
        audio_filename = self._generate_audio_filename(text, speaker, turn, voice)
        audio_path = self.output_dir / audio_filename
        
        try:
            # Map voice to actual voice ID
            voice_id = self.hebrew_voices.get(voice, self.hebrew_voices["default"])
            
            # Prepare request payload for Chatterbox
            payload = {
                "text": text.strip(),
                "voice": voice_id,
                "language": language,
                "options": {
                    "speed": max(0.5, min(2.0, speed)),  # Clamp speed between 0.5 and 2.0
                    "output_format": "wav",
                    "sample_rate": 22050,
                    "quality": "high"
                }
            }
            
            logger.debug(f"Sending TTS request to Chatterbox: {text[:50]}... (voice: {voice_id})")
            
            # Make request to Chatterbox service
            response = self.session.post(
                f"{self.chatterbox_url}/synthesize",
                json=payload,
                timeout=60
            )
            
            processing_time = time.time() - start_time
            
            if response.status_code == 200:
                # Check if response is JSON (error) or binary (audio)
                content_type = response.headers.get('content-type', '').lower()
                
                if 'application/json' in content_type:
                    # JSON response - might be an error or redirect to audio URL
                    json_response = response.json()
                    
                    if 'audio_url' in json_response:
                        # Download audio from provided URL
                        audio_response = self.session.get(json_response['audio_url'], timeout=30)
                        if audio_response.status_code == 200:
                            audio_data = audio_response.content
                        else:
                            raise Exception(f"Failed to download audio from URL: {audio_response.status_code}")
                    else:
                        raise Exception(f"Unexpected JSON response: {json_response}")
                
                elif 'audio' in content_type or 'octet-stream' in content_type:
                    # Binary audio data
                    audio_data = response.content
                else:
                    raise Exception(f"Unexpected content type: {content_type}")
                
                # Validate audio data
                if len(audio_data) < 1000:  # Minimum reasonable size for audio
                    raise Exception(f"Audio data too small ({len(audio_data)} bytes)")
                
                # Save audio file
                with open(audio_path, 'wb') as f:
                    f.write(audio_data)
                
                file_size = len(audio_data)
                duration = self._estimate_audio_duration(audio_data, text)
                
                logger.info(f"TTS synthesis successful: {audio_filename} ({file_size} bytes, {processing_time:.2f}s)")
                
                return TTSResponse(
                    text=text,
                    audio_file_path=str(audio_path),
                    voice=voice,
                    speaker=speaker,
                    turn=turn,
                    duration=duration,
                    file_size=file_size,
                    processing_time=processing_time,
                    success=True
                )
            
            else:
                error_msg = f"Chatterbox service returned status {response.status_code}"
                logger.error(f"{error_msg}: {response.text}")
                
                if use_fallback:
                    return self._create_fallback_response(text, speaker, turn, voice, processing_time, error_msg)
                else:
                    return TTSResponse(
                        text=text,
                        speaker=speaker,
                        turn=turn,
                        processing_time=processing_time,
                        success=False,
                        error_message=error_msg
                    )
        
        except requests.exceptions.Timeout:
            processing_time = time.time() - start_time
            error_msg = "Chatterbox service timeout"
            logger.error(error_msg)
            
            if use_fallback:
                return self._create_fallback_response(text, speaker, turn, voice, processing_time, error_msg)
            else:
                return TTSResponse(
                    text=text,
                    speaker=speaker,
                    turn=turn,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except requests.exceptions.ConnectionError:
            processing_time = time.time() - start_time
            error_msg = "Cannot connect to Chatterbox service"
            logger.error(f"{error_msg}. Is the service running at {self.chatterbox_url}?")
            
            if use_fallback:
                return self._create_fallback_response(text, speaker, turn, voice, processing_time, error_msg)
            else:
                return TTSResponse(
                    text=text,
                    speaker=speaker,
                    turn=turn,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except requests.exceptions.RequestException as e:
            processing_time = time.time() - start_time
            error_msg = f"Chatterbox service request failed: {e}"
            logger.error(error_msg)
            
            if use_fallback:
                return self._create_fallback_response(text, speaker, turn, voice, processing_time, error_msg)
            else:
                return TTSResponse(
                    text=text,
                    speaker=speaker,
                    turn=turn,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Unexpected error in TTS synthesis: {e}"
            logger.error(error_msg)
            
            return TTSResponse(
                text=text,
                speaker=speaker,
                turn=turn,
                processing_time=processing_time,
                success=False,
                error_message=error_msg
            )
    
    def _generate_audio_filename(self, text: str, speaker: str, turn: int, voice: str) -> str:
        """Generate unique audio filename."""
        # Create hash of text for uniqueness
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()[:8]
        timestamp = int(time.time())
        
        return f"{speaker}_turn_{turn:02d}_{voice}_{text_hash}_{timestamp}.wav"
    
    def _estimate_audio_duration(self, audio_data: bytes, text: str) -> float:
        """Estimate audio duration based on text length and data size."""
        try:
            # Simple estimation: ~150 words per minute for Hebrew
            word_count = len(text.split())
            estimated_duration = (word_count / 150) * 60  # Convert to seconds
            
            # Minimum duration based on data size (22050 Hz, 16-bit, mono)
            min_duration = len(audio_data) / (22050 * 2)  # 2 bytes per sample
            
            return max(estimated_duration, min_duration, 1.0)  # At least 1 second
        except:
            return 3.0  # Default fallback
    
    def _create_fallback_response(
        self, 
        text: str, 
        speaker: str, 
        turn: int, 
        voice: str, 
        processing_time: float, 
        original_error: str
    ) -> TTSResponse:
        """Create a fallback response when TTS service is unavailable."""
        logger.warning(f"Creating fallback TTS response due to: {original_error}")
        
        # Generate placeholder audio file (silent WAV)
        audio_filename = self._generate_audio_filename(text, speaker, turn, voice)
        audio_path = self.output_dir / audio_filename
        
        try:
            # Create minimal WAV file with silence
            duration = max(1.0, len(text.split()) * 0.5)  # Estimate duration
            self._create_silent_wav(audio_path, duration)
            
            return TTSResponse(
                text=text,
                audio_file_path=str(audio_path),
                voice=voice,
                speaker=speaker,
                turn=turn,
                duration=duration,
                file_size=audio_path.stat().st_size,
                processing_time=processing_time,
                success=True,  # Still successful, just using fallback
                error_message=f"Fallback mode: {original_error}"
            )
        
        except Exception as e:
            logger.error(f"Failed to create fallback audio file: {e}")
            return TTSResponse(
                text=text,
                speaker=speaker,
                turn=turn,
                processing_time=processing_time,
                success=False,
                error_message=f"Fallback failed: {e}"
            )
    
    def _create_silent_wav(self, file_path: Path, duration: float):
        """Create a silent WAV file for fallback purposes."""
        import wave
        
        sample_rate = 22050
        samples = int(duration * sample_rate)
        
        with wave.open(str(file_path), 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            
            # Write silent audio (zeros)
            silent_data = b'\x00\x00' * samples
            wav_file.writeframes(silent_data)
    
    def batch_synthesize(
        self, 
        texts: list, 
        voice: str = "hebrew_female", 
        speaker: str = "agent", 
        start_turn: int = 1,
        use_fallback: bool = True
    ) -> list:
        """
        Synthesize multiple texts in batch.
        
        Args:
            texts: List of Hebrew texts to convert
            voice: Voice to use for all texts
            speaker: Speaker identifier
            start_turn: Starting turn number
            use_fallback: Whether to use fallback for failures
            
        Returns:
            List of TTSResponse objects
        """
        if not texts:
            return []
        
        results = []
        for i, text in enumerate(texts):
            if not text or not text.strip():
                continue
                
            turn = start_turn + i
            result = self.synthesize_speech(
                text=text,
                voice=voice,
                speaker=speaker,
                turn=turn,
                use_fallback=use_fallback
            )
            results.append(result)
            
            # Small delay between requests to avoid overwhelming the service
            time.sleep(0.1)
        
        return results
    
    def get_available_voices(self) -> Dict[str, str]:
        """Get list of available Hebrew voices."""
        try:
            if not self.is_service_available():
                return self.hebrew_voices
            
            response = self.session.get(f"{self.chatterbox_url}/voices", timeout=10)
            
            if response.status_code == 200:
                voices_data = response.json()
                # Filter for Hebrew voices
                hebrew_voices = {}
                for voice_id, voice_info in voices_data.items():
                    if voice_info.get('language', '').startswith('he'):
                        hebrew_voices[voice_id] = voice_info.get('name', voice_id)
                
                return hebrew_voices if hebrew_voices else self.hebrew_voices
            else:
                logger.warning(f"Could not fetch voices from service: {response.status_code}")
                return self.hebrew_voices
        
        except Exception as e:
            logger.warning(f"Error fetching available voices: {e}")
            return self.hebrew_voices
    
    def get_service_info(self) -> dict:
        """Get information about the Chatterbox TTS service."""
        try:
            if not self.is_service_available():
                return {
                    "available": False,
                    "url": self.chatterbox_url,
                    "error": "Service not accessible"
                }
            
            response = self.session.get(f"{self.chatterbox_url}/info", timeout=10)
            
            if response.status_code == 200:
                info = response.json()
                info["available"] = True
                info["url"] = self.chatterbox_url
                info["output_dir"] = str(self.output_dir)
                return info
            else:
                return {
                    "available": False,
                    "url": self.chatterbox_url,
                    "error": f"Service returned status {response.status_code}"
                }
        
        except Exception as e:
            return {
                "available": False,
                "url": self.chatterbox_url,
                "error": str(e)
            }
    
    def cleanup_old_files(self, max_age_hours: int = 24):
        """Clean up old audio files to save disk space."""
        try:
            cutoff_time = time.time() - (max_age_hours * 3600)
            deleted_count = 0
            
            for audio_file in self.output_dir.glob("*.wav"):
                try:
                    if audio_file.stat().st_mtime < cutoff_time:
                        audio_file.unlink()
                        deleted_count += 1
                except Exception as e:
                    logger.warning(f"Could not delete old file {audio_file}: {e}")
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old audio files")
                
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Cleanup when agent is destroyed."""
        if hasattr(self, 'session'):
            self.session.close()

