"""
Text-to-Speech operations for Claude IT Help Desk Agent
"""
import asyncio
import hashlib
import time
from typing import Optional, Dict
import httpx
from livekit.agents import AgentSession
from livekit.plugins import openai
from config import OPENAI_TTS_VOICE, OPENAI_TTS_SPEED, OPENAI_TTS_REQUEST_TIMEOUT, TTS_DEDUP_WINDOW_S
from logger import get_logger
from performance import record_tts_generation_start, record_tts_generation_complete, record_tts_playback_start, record_end_to_end_latency

logger = get_logger(__name__)

_tts_cache: Dict[str, bytes] = {}
_tts_dedup_window: Dict[str, float] = {}

async def get_http_client() -> httpx.AsyncClient:
    """Get or create HTTP client for TTS requests"""
    return httpx.AsyncClient(timeout=OPENAI_TTS_REQUEST_TIMEOUT)

async def close_http_client():
    """Close HTTP client"""
    pass  # httpx handles cleanup automatically

def contains_sdk_content_fast(text: str) -> bool:
    """Fast check for SDK content in text"""
    if not text or len(text) < 3:
        return False
    
    # Quick checks for common SDK patterns
    text_lower = text.lower()
    sdk_patterns = ["speech_", "livekit", "object at 0x"]
    return any(pattern in text_lower for pattern in sdk_patterns)

async def synth_bytes_openai_speed_optimized(text: str) -> Optional[bytes]:
    """Optimized OpenAI TTS synthesis with caching and deduplication"""
    if not text or not text.strip():
        return None
    
    # Check for SDK content
    if contains_sdk_content_fast(text):
        logger.debug("Skipping TTS for SDK content")
        return None
    
    # Create cache key
    cache_key = hashlib.md5(f"{text}_{OPENAI_TTS_VOICE}_{OPENAI_TTS_SPEED}".encode()).hexdigest()
    
    # Check cache first
    if cache_key in _tts_cache:
        logger.debug(f"TTS cache hit for: '{text[:30]}...'")
        return _tts_cache[cache_key]
    
    # Check deduplication window
    now = time.time()
    if cache_key in _tts_dedup_window:
        if now - _tts_dedup_window[cache_key] < TTS_DEDUP_WINDOW_S:
            logger.debug(f"TTS dedup hit for: '{text[:30]}...'")
            return _tts_cache.get(cache_key)
    
    # Generate new TTS
    start_time = record_tts_generation_start()
    
    try:
        client = await get_http_client()
        
        import os
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OPENAI_API_KEY not found in environment variables")
            return None
            
        response = await client.post(
            "https://api.openai.com/v1/audio/speech",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "tts-1",
                "input": text,
                "voice": OPENAI_TTS_VOICE,
                "speed": OPENAI_TTS_SPEED
            }
        )
        
        if response.status_code == 200:
            audio_data = response.content
            _tts_cache[cache_key] = audio_data
            _tts_dedup_window[cache_key] = now
            
            record_tts_generation_complete(start_time, cached=False)
            logger.debug(f"TTS generated: '{text[:30]}...' ({len(audio_data)} bytes)")
            return audio_data
        else:
            logger.error(f"TTS API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.exception(f"TTS generation error: {e}")
        return None

async def ultra_fast_say(session: AgentSession, text: str):
    """Ultra-fast TTS with optimized caching and streaming"""
    if not text or not text.strip():
        return
    
    # Check for SDK content
    if contains_sdk_content_fast(text):
        logger.debug("Skipping ultra_fast_say for SDK content")
        return
    
    start_time = time.time()
    
    try:
        # Try to get cached audio first
        cache_key = hashlib.md5(f"{text}_{OPENAI_TTS_VOICE}_{OPENAI_TTS_SPEED}".encode()).hexdigest()
        
        if cache_key in _tts_cache:
            audio_data = _tts_cache[cache_key]
            record_tts_generation_complete(start_time, cached=True)
        else:
            # Generate new audio
            audio_data = await synth_bytes_openai_speed_optimized(text)
            if not audio_data:
                logger.warning(f"Failed to generate TTS for: '{text[:30]}...'")
                return
        
        # Play audio
        record_tts_playback_start(text)
        
        # Use LiveKit's audio streaming
        await session.say(text)
        
        # Record end-to-end latency
        record_end_to_end_latency(start_time)
        
        logger.debug(f"ultra_fast_say completed: '{text[:30]}...'")
        
    except Exception as e:
        logger.exception(f"ultra_fast_say error: {e}")
        # Fallback to regular say
        try:
            await session.say(text)
        except Exception as e2:
            logger.exception(f"Fallback say failed: {e2}")

def _ensure_dir(path: str):
    """Ensure directory exists"""
    import os
    os.makedirs(path, exist_ok=True)
