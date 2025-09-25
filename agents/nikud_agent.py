"""
NikudAgent: Handles Hebrew text nikud (diacritics) processing using Phonikud service.
"""

import logging
import requests
import time
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class NikudResponse(BaseModel):
    """Response from nikud processing."""
    text: str
    nikud_text: str
    confidence: float = Field(default=1.0, description="Processing confidence")
    processing_time: float = Field(default=0.0, description="Time taken in seconds")
    success: bool = Field(default=True)
    error_message: Optional[str] = None

class NikudAgent:
    """Agent for adding nikud (diacritics) to Hebrew text using Phonikud service."""
    
    def __init__(self, phonikud_url: str = "http://localhost:8000"):
        """
        Initialize NikudAgent.
        
        Args:
            phonikud_url: URL of the Phonikud service
        """
        self.phonikud_url = phonikud_url.rstrip('/')
        self.session = requests.Session()
        self.session.timeout = 30
        
        # Test connection on initialization
        if self.is_service_available():
            logger.info(f"NikudAgent initialized successfully with Phonikud at {phonikud_url}")
        else:
            logger.warning(f"NikudAgent initialized but Phonikud service not available at {phonikud_url}")
    
    def is_service_available(self) -> bool:
        """Check if Phonikud service is running and accessible."""
        try:
            response = self.session.get(f"{self.phonikud_url}/health", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.debug(f"Phonikud service check failed: {e}")
            return False
        except Exception as e:
            logger.debug(f"Unexpected error checking Phonikud service: {e}")
            return False
    
    def add_nikud(self, text: str, use_fallback: bool = True) -> NikudResponse:
        """
        Add nikud to Hebrew text using Phonikud service.
        
        Args:
            text: Hebrew text to process
            use_fallback: Whether to use fallback when service unavailable
            
        Returns:
            NikudResponse with nikud-added text
        """
        if not text or not text.strip():
            return NikudResponse(
                text=text,
                nikud_text=text,
                success=True,
                error_message="Empty text provided"
            )
        
        start_time = time.time()
        
        try:
            # Prepare request payload
            payload = {
                "text": text.strip(),
                "options": {
                    "add_nikud": True,
                    "output_format": "text"
                }
            }
            
            # Make request to Phonikud service
            logger.debug(f"Sending text to Phonikud: {text[:50]}...")
            response = self.session.post(
                f"{self.phonikud_url}/add_nikud",
                json=payload,
                timeout=30
            )
            
            processing_time = time.time() - start_time
            
            if response.status_code == 200:
                result_data = response.json()
                
                # Extract nikud text from response
                nikud_text = result_data.get("nikud_text", text)
                confidence = result_data.get("confidence", 1.0)
                
                logger.info(f"Nikud processing successful ({processing_time:.2f}s)")
                
                return NikudResponse(
                    text=text,
                    nikud_text=nikud_text,
                    confidence=confidence,
                    processing_time=processing_time,
                    success=True
                )
            
            else:
                error_msg = f"Phonikud service returned status {response.status_code}"
                logger.error(f"{error_msg}: {response.text}")
                
                if use_fallback:
                    return self._fallback_processing(text, processing_time, error_msg)
                else:
                    return NikudResponse(
                        text=text,
                        nikud_text=text,
                        processing_time=processing_time,
                        success=False,
                        error_message=error_msg
                    )
        
        except requests.exceptions.Timeout:
            processing_time = time.time() - start_time
            error_msg = "Phonikud service timeout"
            logger.error(error_msg)
            
            if use_fallback:
                return self._fallback_processing(text, processing_time, error_msg)
            else:
                return NikudResponse(
                    text=text,
                    nikud_text=text,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except requests.exceptions.ConnectionError:
            processing_time = time.time() - start_time
            error_msg = "Cannot connect to Phonikud service"
            logger.error(f"{error_msg}. Is the service running at {self.phonikud_url}?")
            
            if use_fallback:
                return self._fallback_processing(text, processing_time, error_msg)
            else:
                return NikudResponse(
                    text=text,
                    nikud_text=text,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except requests.exceptions.RequestException as e:
            processing_time = time.time() - start_time
            error_msg = f"Phonikud service request failed: {e}"
            logger.error(error_msg)
            
            if use_fallback:
                return self._fallback_processing(text, processing_time, error_msg)
            else:
                return NikudResponse(
                    text=text,
                    nikud_text=text,
                    processing_time=processing_time,
                    success=False,
                    error_message=error_msg
                )
        
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Unexpected error in nikud processing: {e}"
            logger.error(error_msg)
            
            return NikudResponse(
                text=text,
                nikud_text=text,
                processing_time=processing_time,
                success=False,
                error_message=error_msg
            )
    
    def _fallback_processing(self, text: str, processing_time: float, original_error: str) -> NikudResponse:
        """
        Fallback processing when Phonikud service is unavailable.
        Returns original text as nikud text.
        """
        logger.warning(f"Using fallback nikud processing due to: {original_error}")
        
        return NikudResponse(
            text=text,
            nikud_text=text,  # Return original text as fallback
            confidence=0.5,  # Lower confidence for fallback
            processing_time=processing_time,
            success=True,  # Still successful, just using fallback
            error_message=f"Fallback mode: {original_error}"
        )
    
    def batch_add_nikud(self, texts: list, use_fallback: bool = True) -> list:
        """
        Process multiple texts in batch for better efficiency.
        
        Args:
            texts: List of Hebrew texts to process
            use_fallback: Whether to use fallback when service unavailable
            
        Returns:
            List of NikudResponse objects
        """
        if not texts:
            return []
        
        # Check if service supports batch processing
        if self.is_service_available():
            try:
                start_time = time.time()
                
                payload = {
                    "texts": [text.strip() for text in texts if text.strip()],
                    "options": {
                        "add_nikud": True,
                        "output_format": "text"
                    }
                }
                
                response = self.session.post(
                    f"{self.phonikud_url}/batch_add_nikud",
                    json=payload,
                    timeout=60
                )
                
                processing_time = time.time() - start_time
                
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    
                    batch_responses = []
                    for i, text in enumerate(texts):
                        if i < len(results):
                            result = results[i]
                            batch_responses.append(NikudResponse(
                                text=text,
                                nikud_text=result.get("nikud_text", text),
                                confidence=result.get("confidence", 1.0),
                                processing_time=processing_time / len(texts),
                                success=True
                            ))
                        else:
                            # Fallback for missing results
                            batch_responses.append(NikudResponse(
                                text=text,
                                nikud_text=text,
                                confidence=0.5,
                                processing_time=0,
                                success=True,
                                error_message="Batch processing incomplete"
                            ))
                    
                    logger.info(f"Batch nikud processing successful: {len(texts)} texts in {processing_time:.2f}s")
                    return batch_responses
            
            except Exception as e:
                logger.warning(f"Batch processing failed: {e}, falling back to individual processing")
        
        # Fallback to individual processing
        results = []
        for text in texts:
            results.append(self.add_nikud(text, use_fallback))
        
        return results
    
    def get_service_info(self) -> dict:
        """Get information about the Phonikud service."""
        try:
            if not self.is_service_available():
                return {
                    "available": False,
                    "url": self.phonikud_url,
                    "error": "Service not accessible"
                }
            
            response = self.session.get(f"{self.phonikud_url}/info", timeout=10)
            
            if response.status_code == 200:
                info = response.json()
                info["available"] = True
                info["url"] = self.phonikud_url
                return info
            else:
                return {
                    "available": False,
                    "url": self.phonikud_url,
                    "error": f"Service returned status {response.status_code}"
                }
        
        except Exception as e:
            return {
                "available": False,
                "url": self.phonikud_url,
                "error": str(e)
            }
    
    def __del__(self):
        """Cleanup when agent is destroyed."""
        if hasattr(self, 'session'):
            self.session.close()

