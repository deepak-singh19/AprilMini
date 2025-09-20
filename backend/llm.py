"""
LLM streaming and processing for Claude IT Help Desk Agent
"""
import asyncio
import inspect
from typing import Any, Callable, Dict, Optional
from livekit.agents import AgentSession
from livekit.plugins import openai
from config import LLM_SENTENCE_PAUSE_TIMEOUT, LLM_MIN_START_CHAR, _FUNCTION_PATTERN
from logger import get_logger
from performance import record_llm_start, record_llm_first_token, record_llm_sentence_complete, metrics

logger = get_logger(__name__)

def extract_text_simple(obj: Any) -> str:
    """Extract text from various LLM response objects"""
    if isinstance(obj, str):
        return obj
    elif hasattr(obj, 'content'):
        if isinstance(obj.content, str):
            return obj.content
        elif isinstance(obj.content, list):
            return " ".join(str(item) for item in obj.content)
    elif hasattr(obj, 'text'):
        return str(obj.text)
    elif hasattr(obj, 'message'):
        return str(obj.message)
    elif hasattr(obj, 'choices') and obj.choices:
        choice = obj.choices[0]
        if hasattr(choice, 'message') and hasattr(choice.message, 'content'):
            return str(choice.message.content)
    elif hasattr(obj, 'response'):
        return str(obj.response)
    else:
        return str(obj)

def should_use_function_call_optimized(prompt: str) -> bool:
    """Optimized function call detection"""
    if not prompt or len(prompt) < LLM_MIN_START_CHAR:
        return False
    return bool(_FUNCTION_PATTERN.search(prompt))

async def _get_room_from_session(session: AgentSession):
    """Get room from session"""
    try:
        return getattr(session, 'room', None)
    except Exception:
        return None

async def send_chunk_to_livekit(session: AgentSession, text: str, end: bool = False, attributes: Optional[dict] = None) -> bool:
    """Send text chunk to LiveKit"""
    try:
        room = await _get_room_from_session(session)
        if not room:
            return False
        
        # Use LiveKit's data channel for streaming
        if hasattr(room, 'local_participant'):
            participant = room.local_participant
            if participant and hasattr(participant, 'publish_data'):
                data = {
                    "type": "llm_chunk",
                    "text": text,
                    "end": end,
                    "timestamp": asyncio.get_event_loop().time()
                }
                if attributes:
                    data.update(attributes)
                
                await participant.publish_data(data.encode('utf-8'))
                return True
    except Exception as e:
        logger.debug(f"send_chunk_to_livekit error: {e}")
    return False

async def llm_stream_worker_with_timeout(session: AgentSession, prompt: str, timeout_s: float = 4.0):
    """LLM stream worker with timeout"""
    try:
        await asyncio.wait_for(llm_stream_worker(session, prompt), timeout=timeout_s)
    except asyncio.TimeoutError:
        logger.warning(f"LLM stream worker timeout after {timeout_s}s")
    except Exception as e:
        logger.exception(f"LLM stream worker error: {e}")

def _call_accepts_arg(fn: Callable[..., Any]) -> bool:
    """Check if function accepts arguments"""
    try:
        sig = inspect.signature(fn)
        return len(sig.parameters) > 0
    except Exception:
        return False

async def _try_stream_or_generate_from(obj: Any, prompt: str, session: AgentSession, first_token_recorded_ref: Dict[str, bool]) -> bool:
    """Try to stream or generate from LLM object"""
    try:
        # Try streaming methods first
        if hasattr(obj, 'agenerate_stream'):
            logger.debug("Trying agenerate_stream")
            async for chunk in obj.agenerate_stream(prompt):
                if not first_token_recorded_ref["val"]:
                    record_llm_first_token(extract_text_simple(chunk))
                    first_token_recorded_ref["val"] = True
                
                text = extract_text_simple(chunk)
                if text:
                    await send_chunk_to_livekit(session, text)
                    metrics.llm_chunks_processed += 1
            return True
            
        elif hasattr(obj, 'stream'):
            logger.debug("Trying stream")
            if _call_accepts_arg(obj.stream):
                stream = obj.stream(prompt)
            else:
                stream = obj.stream()
            
            async for chunk in stream:
                if not first_token_recorded_ref["val"]:
                    record_llm_first_token(extract_text_simple(chunk))
                    first_token_recorded_ref["val"] = True
                
                text = extract_text_simple(chunk)
                if text:
                    await send_chunk_to_livekit(session, text)
                    metrics.llm_chunks_processed += 1
            return True
            
        elif hasattr(obj, 'agenerate'):
            logger.debug("Trying agenerate")
            result = await obj.agenerate(prompt)
            text = extract_text_simple(result)
            if text:
                record_llm_first_token(text)
                await send_chunk_to_livekit(session, text, end=True)
                metrics.llm_chunks_processed += 1
            return True
            
        elif hasattr(obj, 'generate'):
            logger.debug("Trying generate")
            result = obj.generate(prompt)
            text = extract_text_simple(result)
            if text:
                record_llm_first_token(text)
                await send_chunk_to_livekit(session, text, end=True)
                metrics.llm_chunks_processed += 1
            return True
            
    except Exception as e:
        logger.debug(f"Stream/generate attempt failed: {e}")
    
    return False

async def llm_stream_worker(session: AgentSession, prompt: str):
    """Main LLM streaming worker"""
    record_llm_start(prompt)
    first_token_recorded_ref = {"val": False}
    
    try:
        # Try to get LLM from session
        llm_obj = getattr(session, 'llm', None)
        if llm_obj:
            logger.debug("Using session.llm for streaming")
            success = await _try_stream_or_generate_from(llm_obj, prompt, session, first_token_recorded_ref)
            if success:
                logger.debug("LLM streaming completed successfully")
                return
        
        # Try to get agent from session
        agent_obj = getattr(session, '_agent', None)
        if agent_obj:
            logger.debug("Using session._agent for streaming")
            success = await _try_stream_or_generate_from(agent_obj, prompt, session, first_token_recorded_ref)
            if success:
                logger.debug("Agent streaming completed successfully")
                return
        
        # Fallback: try direct generation
        logger.debug("Fallback to direct generation")
        if hasattr(session, 'generate_reply'):
            try:
                speech_handle = await session.generate_reply(user_input=prompt)
                logger.debug("generate_reply completed")
                metrics.llm_chunks_processed += 1
                return
            except Exception as e:
                logger.debug(f"generate_reply failed: {e}")
        
        # Final fallback
        logger.warning("No streaming method available, using fallback")
        if not first_token_recorded_ref["val"]:
            record_llm_first_token("")
        
    except Exception as e:
        logger.exception(f"llm_stream_worker error: {e}")
        if not first_token_recorded_ref["val"]:
            record_llm_first_token("")

async def llm_stream_consumer(session: AgentSession):
    """LLM stream consumer for processing transcripts"""
    logger.info("🎯 Starting transcript stream consumer (optimized)")
    
    try:
        while True:
            await asyncio.sleep(0.1)  # Prevent busy waiting
            
            # Check if session is still active
            if not session or getattr(session, '_closed', False):
                break
                
    except asyncio.CancelledError:
        logger.info("transcript_stream_consumer cancelled")
    except Exception as e:
        logger.exception(f"transcript_stream_consumer error: {e}")

async def _llm_pause_flush_worker(session: AgentSession):
    """LLM pause and flush worker for sentence completion"""
    try:
        while True:
            await asyncio.sleep(LLM_SENTENCE_PAUSE_TIMEOUT)
            
            # Check if we should flush
            if hasattr(session, '_pending_text') and session._pending_text:
                text = session._pending_text
                session._pending_text = ""
                
                if text.strip():
                    record_llm_sentence_complete(text)
                    await send_chunk_to_livekit(session, text, end=True)
                    
    except asyncio.CancelledError:
        logger.debug("_llm_pause_flush_worker cancelled")
    except Exception as e:
        logger.exception(f"_llm_pause_flush_worker error: {e}")
