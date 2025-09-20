"""
Main entry point and agent setup for Claude IT Help Desk Agent
"""
import asyncio
import os
import time
from livekit.agents import (
    Agent,
    AgentSession,
    AutoSubscribe,
    WorkerOptions,
    cli,
    RunContext
)
from livekit.plugins import deepgram, openai, silero

from config import (
    OPENAI_TTS_VOICE, OPENAI_TTS_SPEED, SESSION_TIMEOUT
)
from logger import get_logger
from database import ultra_db
from performance import log_performance_summary
from tts import ultra_fast_say
from llm import llm_stream_consumer
from tools import ALL_TOOLS

logger = get_logger(__name__)

def setup_event_based_transcript_streaming(session: AgentSession):
    """Setup event-based transcript streaming"""
    logger.info("🔌 Setting up event-based transcript streaming...")
    
    # Store original transcript handler
    original_handler = getattr(session, '_on_transcript', None)
    
    def enhanced_transcript_handler(transcript: str, is_final: bool = True):
        """Enhanced transcript handler with event-based processing"""
        try:
            if is_final and transcript and transcript.strip():
                logger.info(f"📝 Transcript received (final): '{transcript[:50]}...' ({len(transcript)} chars)")
                
                # Emit event for LLM processing
                if hasattr(session, 'emit'):
                    session.emit('user_input_transcribed', {
                        'transcript': transcript,
                        'is_final': is_final,
                        'timestamp': time.time()
                    })
                
                logger.info(f"📤 Final transcript queued for streaming: '{transcript[:50]}...'")
            elif not is_final and transcript and transcript.strip():
                logger.debug(f"📥 Interim transcript: '{transcript[:30]}...' (not queued)")
                
        except Exception as e:
            logger.exception(f"Enhanced transcript handler error: {e}")
        
        # Call original handler if it exists
        if original_handler:
            try:
                original_handler(transcript, is_final)
            except Exception as e:
                logger.debug(f"Original transcript handler error: {e}")
    
    # Set the enhanced handler
    session._on_transcript = enhanced_transcript_handler
    
    # Register event handler
    if hasattr(session, 'on'):
        session.on('user_input_transcribed', lambda event: logger.debug("✅ Event handler registered for 'user_input_transcribed'"))
    
    logger.info("✅ Event handler registered for 'user_input_transcribed'")
    return session

async def claude_streaming_entrypoint(ctx: RunContext):
    """Main entry point for Claude streaming agent"""
    logger.info("🚀 Starting Claude Streaming Agent")
    
    # Initialize database
    await ultra_db.init_database()
    
    transcript_consumer_task = None
    session = None
    
    try:
        # Connect to LiveKit
        await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)
        await ctx.wait_for_participant()
        logger.info("✅ Participant connected")
        
        # Create STT provider
        try:
            logger.info("Creating Deepgram STT...")
            stt_provider = deepgram.STT(
                model="nova-2",
                language="en-US",
                sample_rate=16000,
                endpointing_ms=500
            )
            logger.info("Deepgram STT instantiated")
        except Exception as e:
            logger.exception("Deepgram STT failed: %s", e)
            # Fallback to a simple STT provider or skip STT
            logger.warning("No STT provider available, continuing without STT")
            stt_provider = None
        
        # Create LLM provider
        llm_provider = openai.LLM(
            model="gpt-4o-mini", 
            temperature=0.1
        )
        
        # Create session
        session = AgentSession(
            stt=stt_provider,
            llm=llm_provider,
            tts=openai.TTS(voice=OPENAI_TTS_VOICE, model="tts-1", speed=OPENAI_TTS_SPEED),
            vad=None
        )
        
        # Setup transcript streaming
        session = setup_event_based_transcript_streaming(session)
        transcript_consumer_task = asyncio.create_task(llm_stream_consumer(session))
        logger.info("Transcript streaming consumer started")
        
        # Create agent with tools
        agent = Agent(
            instructions="""You are a professional IT Help Desk assistant. ALWAYS follow this exact order:

1. FIRST: Greet and ask for name and email
2. SECOND: Ask for phone number 
3. THIRD: Ask for address
4. Fourth: Ask what IT issue they need help with
5. Fifth: Quote the price and ask for confirmation
6. Sixth: Finalize the ticket

SUPPORTED SERVICES (only these 4):
- Wi-Fi not working: $20
- Email login issues - password reset: $15  
- Slow laptop performance - CPU change: $25
- Printer problems - power plug change: $10

CONVERSATION RULES:
- Be concise and professional
- Collect information in the exact order above
- Don't ask about the issue until you have name, email, phone, AND address
- ALWAYS use function tools for each step - NEVER ask for more details
- When user describes an issue, IMMEDIATELY call quote_price_for_issue function
- NEVER ask "Can you please describe the problem?" or "I need more information"
- NEVER ask "Could you please provide more details about the problem?"
- Handle corrections gracefully with edit_ticket_info
- Stay under 2 seconds response time
- Quote the price and ask for confirmation and then finalize the ticket
- Give confirmation number at the end

VALIDATION RULES:
- Email must be valid format (user@domain.com)
- Phone must be 10-11 digits (US format)
- If validation fails, ask user to provide correct information
- Be helpful and explain what format is expected
- For emails, you can accept spoken formats like "user at domain dot com"
- Always normalize spoken emails to proper format before validation

CRITICAL: When user mentions ANY of these issues, call quote_price_for_issue immediately:
- "printer" or "print" → Call quote_price_for_issue
- "wifi" or "wi-fi" or "internet" or "network" or "connection" or "connected" → Call quote_price_for_issue  
- "email" or "password" or "login" → Call quote_price_for_issue
- "laptop" or "slow" or "computer" or "performance" → Call quote_price_for_issue

DO NOT ask for more details about the issue. Just call quote_price_for_issue immediately when you detect any of these keywords.

EXAMPLE FLOW (Golden Path):
Bot: "Welcome to IT Help Desk. May I have your name and email?"
User: "I'm Alice, alice@example.com."
Bot: "Thanks, Alice. What's your phone number?"
User: "Phone is 555-1234."
Bot: "Got it. What's your address?"
User: "10 Main Street."
Bot: "Perfect! What issue are you facing today?"
User: "My laptop is slow."
Bot: "That's one of our supported issues. The service fee is $25. Should I create a ticket?"
User: "Yes."
Bot: "Ticket created. Your confirmation number is TK-ABC123. You'll get confirmation at alice@example.com. Thank you!"

SPOKEN EMAIL EXAMPLES:
User: "My email is deepak nine six one five three at g mail dot com"
Bot: "Thanks, Deepak. Got your email: deepak96153@gmail.com. What's your phone number?"

Always be helpful and professional. If they want to change information, use edit_ticket_info.""",
            tools=ALL_TOOLS,
            llm=llm_provider
        )
        
        # Start session
        await session.start(agent=agent, room=ctx.room)
        logger.info("Session started successfully")
        
        # Greet user
        greet_text = "Welcome to April Mini IT Help Desk. May I have your name and email?"
        try:
            await ultra_fast_say(session, greet_text)
            logger.info("Greeting attempted; ultra_fast_say executed")
        except Exception as e:
            logger.exception("Greeting failed: %s", e)
            try:
                await session.say(greet_text)
            except Exception as e2:
                logger.exception("Fallback greeting failed: %s", e2)
        
        # Main session loop
        start_time = time.time()
        timeout = SESSION_TIMEOUT
        
        while not getattr(ultra_db, "ticket_finalized", False):
            if time.time() - start_time > timeout:
                try:
                    await ultra_fast_say(session, "Session timeout. Thanks for calling!")
                except Exception:
                    logger.debug("timeout say failed")
                logger.info("Session timeout reached")
                break
            
            await asyncio.sleep(0.1)
        
        # Final message
        try:
            if session and getattr(ultra_db, "ticket_finalized", False):
                await ultra_fast_say(session, "Your ticket has been generated and emailed. Thank you — goodbye.")
        except Exception:
            logger.debug("Failed to play final closing TTS")
        
    except Exception as e:
        logger.exception("Claude streaming entrypoint error: %s", e)
    finally:
        # Cleanup
        if transcript_consumer_task:
            try:
                transcript_consumer_task.cancel()
                await asyncio.wait_for(transcript_consumer_task, timeout=1.0)
            except Exception:
                logger.debug("transcript_consumer_task cancel/cleanup complete or timed out")
        
        try:
            room = getattr(ctx, "room", None)
            if room and not getattr(room, "closed", False):
                await room.disconnect()
        except Exception:
            pass
        
        try:
            await ultra_db.close()
        except Exception:
            pass
        
        # Log final metrics
        log_performance_summary()

if __name__ == "__main__":
    # Environment defaults
    os.environ.setdefault("OPENAI_TTS_VOICE", "alloy")
    os.environ.setdefault("OPENAI_TTS_SPEED", "1.4")
    os.environ.setdefault("OPENAI_TTS_REQUEST_TIMEOUT", "6.0")
    os.environ.setdefault("LLM_SENTENCE_PAUSE_TIMEOUT", "0.22")
    os.environ.setdefault("LLM_MIN_START_CHAR", "8")
    os.environ.setdefault("TTS_DEDUP_WINDOW_S", "1.0")
    os.environ.setdefault("HTTPX_DEFAULT_TIMEOUT", "8.0")
    os.environ.setdefault("HTTPX_READ_TIMEOUT", "5.0")
    
    try:
        cli.run_app(WorkerOptions(entrypoint_fnc=claude_streaming_entrypoint))
    finally:
        log_performance_summary()
