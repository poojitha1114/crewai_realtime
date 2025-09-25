"""
Mock Chatterbox TTS Server - Provides Hebrew text-to-speech synthesis endpoints.
This is a minimal mock server to prevent connection errors in TTSAgent.
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn
import time
import logging
import wave
import io

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mock Chatterbox TTS Server", version="1.0.0")

class TTSRequest(BaseModel):
    """Request model for TTS synthesis."""
    text: str
    voice: Optional[str] = "he-IL-HilaNeural"
    language: Optional[str] = "he-IL"
    options: Optional[Dict[str, Any]] = {}

class SimpleTTSRequest(BaseModel):
    """Simple TTS request model."""
    text: str

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "chatterbox", "timestamp": time.time()}

@app.get("/info")
async def service_info():
    """Service information endpoint."""
    return {
        "service": "chatterbox",
        "version": "1.0.0-mock",
        "description": "Mock Hebrew text-to-speech service",
        "endpoints": ["/health", "/info", "/synthesize", "/tts", "/voices", "/fake_audio.wav"],
        "supported_languages": ["he", "he-IL"],
        "supported_voices": ["he-IL-AvriNeural", "he-IL-HilaNeural"],
        "mock": True
    }

@app.get("/voices")
async def get_voices():
    """Get available Hebrew voices."""
    return {
        "he-IL-AvriNeural": {
            "name": "Avri (Hebrew Male)",
            "language": "he-IL",
            "gender": "male",
            "quality": "neural"
        },
        "he-IL-HilaNeural": {
            "name": "Hila (Hebrew Female)", 
            "language": "he-IL",
            "gender": "female",
            "quality": "neural"
        }
    }

@app.post("/synthesize")
async def synthesize_speech(request: TTSRequest):
    """
    Synthesize Hebrew text to speech.
    Returns a mock WAV audio file.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Empty text provided")
    
    text = request.text.strip()
    voice = request.voice or "he-IL-HilaNeural"
    
    logger.info(f"Synthesizing speech for text: {text[:50]}... (voice: {voice})")
    
    # Create a mock WAV file
    audio_data = _create_mock_audio(text, voice)
    
    return Response(
        content=audio_data,
        media_type="audio/wav",
        headers={
            "Content-Disposition": "attachment; filename=synthesized_speech.wav",
            "X-Audio-Duration": str(_estimate_duration(text)),
            "X-Voice-Used": voice
        }
    )

@app.post("/tts")
async def tts_endpoint(request: SimpleTTSRequest):
    """
    Simple TTS endpoint that returns an audio URL.
    This matches the format expected by some TTS clients.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Empty text provided")
    
    text = request.text.strip()
    
    logger.info(f"TTS request for text: {text[:50]}...")
    
    # Return URL to fake audio file
    return {
        "audio_url": "http://localhost:8001/fake_audio.wav",
        "text": text,
        "voice": "he-IL-HilaNeural",
        "duration": _estimate_duration(text)
    }

@app.get("/fake_audio.wav")
async def get_fake_audio():
    """
    Serve a fake audio WAV file.
    This endpoint provides the audio file referenced in the /tts response.
    """
    logger.info("Serving fake audio file")
    
    # Create a simple mock audio file
    audio_data = _create_mock_audio("Sample Hebrew text", "he-IL-HilaNeural")
    
    return Response(
        content=audio_data,
        media_type="audio/wav",
        headers={
            "Content-Disposition": "attachment; filename=fake_audio.wav",
            "X-Audio-Duration": "3.0"
        }
    )

def _create_mock_audio(text: str, voice: str) -> bytes:
    """
    Create a mock WAV audio file with silence.
    The duration is based on the text length.
    """
    # Estimate duration based on text length (roughly 150 words per minute)
    duration = _estimate_duration(text)
    
    # Audio parameters
    sample_rate = 22050
    channels = 1  # Mono
    sample_width = 2  # 16-bit
    
    # Calculate number of frames
    frames = int(duration * sample_rate)
    
    # Create WAV file in memory
    wav_buffer = io.BytesIO()
    
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        
        # Create silence (zeros) with a tiny bit of variation to make it more realistic
        silence_data = bytearray(frames * channels * sample_width)
        
        # Add very quiet random noise to make it sound more like real audio
        for i in range(0, len(silence_data), 2):
            # Add tiny random variation (very quiet)
            noise = int((hash(str(i)) % 21) - 10)  # Range: -10 to 10
            silence_data[i] = noise & 0xFF
            silence_data[i + 1] = (noise >> 8) & 0xFF
        
        wav_file.writeframes(bytes(silence_data))
    
    wav_buffer.seek(0)
    return wav_buffer.read()

def _estimate_duration(text: str) -> float:
    """
    Estimate audio duration based on text length.
    Assumes roughly 150 words per minute for Hebrew.
    """
    word_count = len(text.split())
    if word_count == 0:
        return 1.0
    
    # 150 words per minute = 2.5 words per second
    duration = word_count / 2.5
    
    # Minimum 1 second, maximum 30 seconds for mock
    return max(1.0, min(duration, 30.0))

if __name__ == "__main__":
    logger.info("Starting Mock Chatterbox TTS Server on port 8001...")
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
