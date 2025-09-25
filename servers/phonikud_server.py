"""
Mock Phonikud Server - Provides Hebrew nikud (diacritics) processing endpoints.
This is a minimal mock server to prevent connection errors in NikudAgent.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mock Phonikud Server", version="1.0.0")

class NikudRequest(BaseModel):
    """Request model for nikud processing."""
    text: str
    options: Optional[Dict[str, Any]] = {}

class BatchNikudRequest(BaseModel):
    """Request model for batch nikud processing."""
    texts: List[str]
    options: Optional[Dict[str, Any]] = {}

class NikudResult(BaseModel):
    """Result model for nikud processing."""
    nikud_text: str
    confidence: float = 1.0

class BatchNikudResult(BaseModel):
    """Result model for batch nikud processing."""
    results: List[NikudResult]

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "phonikud", "timestamp": time.time()}

@app.get("/info")
async def service_info():
    """Service information endpoint."""
    return {
        "service": "phonikud",
        "version": "1.0.0-mock",
        "description": "Mock Hebrew nikud processing service",
        "endpoints": ["/health", "/info", "/add_nikud", "/batch_add_nikud"],
        "supported_languages": ["he", "he-IL"],
        "mock": True
    }

@app.post("/add_nikud", response_model=NikudResult)
async def add_nikud(request: NikudRequest):
    """
    Add nikud (diacritics) to Hebrew text.
    This is a mock implementation that returns dummy nikud text.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Empty text provided")
    
    text = request.text.strip()
    
    # Mock nikud processing - add some common Hebrew diacritics
    # This is a very basic mock that just adds some vowel marks
    mock_nikud_text = _add_mock_nikud(text)
    
    logger.info(f"Processed nikud for text: {text[:50]}...")
    
    return NikudResult(
        nikud_text=mock_nikud_text,
        confidence=0.95  # High confidence for mock
    )

@app.post("/batch_add_nikud", response_model=BatchNikudResult)
async def batch_add_nikud(request: BatchNikudRequest):
    """
    Add nikud to multiple Hebrew texts in batch.
    """
    if not request.texts:
        raise HTTPException(status_code=400, detail="No texts provided")
    
    results = []
    for text in request.texts:
        if text and text.strip():
            mock_nikud_text = _add_mock_nikud(text.strip())
            results.append(NikudResult(
                nikud_text=mock_nikud_text,
                confidence=0.95
            ))
        else:
            results.append(NikudResult(
                nikud_text="",
                confidence=0.0
            ))
    
    logger.info(f"Processed batch nikud for {len(request.texts)} texts")
    
    return BatchNikudResult(results=results)

@app.post("/process")
async def process_text(data: dict):
    """
    Generic process endpoint that accepts text or audio input.
    Returns a dummy transcription as requested.
    """
    input_data = data.get("input", data.get("text", ""))
    
    if not input_data:
        raise HTTPException(status_code=400, detail="No input provided")
    
    # Convert input to string if it's not already
    input_str = str(input_data)
    
    logger.info(f"Processing input: {input_str[:50]}...")
    
    return {
        "transcription": f"mocked transcription of {input_str}"
    }

def _add_mock_nikud(text: str) -> str:
    """
    Add mock nikud (Hebrew diacritics) to text.
    This is a very basic implementation for demonstration.
    """
    # Hebrew vowel marks (nikud)
    vowel_marks = {
        'א': 'אָ',  # alef with qamats
        'ב': 'בְּ',  # bet with shva and dagesh
        'ג': 'גִּ',  # gimel with hiriq and dagesh
        'ד': 'דַּ',  # dalet with patah and dagesh
        'ה': 'הֶ',   # he with segol
        'ו': 'וּ',   # vav with shuruk
        'ז': 'זֶ',   # zayin with segol
        'ח': 'חַ',   # het with patah
        'ט': 'טִ',   # tet with hiriq
        'י': 'יִ',   # yod with hiriq
        'כ': 'כְּ',  # kaf with shva and dagesh
        'ל': 'לְ',   # lamed with shva
        'מ': 'מַ',   # mem with patah
        'ן': 'ן',    # final nun (no change)
        'נ': 'נַ',   # nun with patah
        'ס': 'סִ',   # samekh with hiriq
        'ע': 'עַ',   # ayin with patah
        'פ': 'פְּ',  # pe with shva and dagesh
        'ץ': 'ץ',    # final tsadi (no change)
        'צ': 'צִ',   # tsadi with hiriq
        'ק': 'קַ',   # qof with patah
        'ר': 'רַ',   # resh with patah
        'ש': 'שְׁ',  # shin with shva and shin dot
        'ת': 'תַּ',  # tav with patah and dagesh
    }
    
    # Apply mock nikud to some characters (not all to keep it realistic)
    result = ""
    for i, char in enumerate(text):
        if char in vowel_marks and i % 3 == 0:  # Add nikud to every 3rd applicable character
            result += vowel_marks[char]
        else:
            result += char
    
    return result

if __name__ == "__main__":
    logger.info("Starting Mock Phonikud Server on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
