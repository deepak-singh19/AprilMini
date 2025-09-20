"""
Configuration module for Claude IT Help Desk Agent
"""
import os
import re
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "claude_helpdesk_tickets.sqlite")

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "claude_agent.log")

OPENAI_TTS_VOICE = os.getenv("OPENAI_TTS_VOICE", "alloy")
OPENAI_TTS_SPEED = float(os.getenv("OPENAI_TTS_SPEED", "1.4"))
OPENAI_TTS_REQUEST_TIMEOUT = float(os.getenv("OPENAI_TTS_REQUEST_TIMEOUT", "6.0"))
TTS_DEDUP_WINDOW_S = float(os.getenv("TTS_DEDUP_WINDOW_S", "1.0"))

LLM_SENTENCE_PAUSE_TIMEOUT = float(os.getenv("LLM_SENTENCE_PAUSE_TIMEOUT", "0.22"))
LLM_MIN_START_CHAR = int(os.getenv("LLM_MIN_START_CHAR", "8"))

SESSION_TIMEOUT = float(os.getenv("SESSION_TIMEOUT", "300"))  # 5 minutes default

SUPPORTED_SERVICES = {
    "wifi": {"name": "Wi-Fi not working", "price": 20},
    "email": {"name": "Email login issues", "price": 15},
    "laptop": {"name": "Laptop performance issues", "price": 25},
    "printer": {"name": "Printer problems", "price": 10}
}

PERFORMANCE_METRICS = {
    "end_to_end": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "transcript_to_llm": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "llm_first_token": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "llm_to_tts": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "tts_generation": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "tts_playback": {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0},
    "cache_hit_rate": 0.0,
    "throughput": {"transcripts": 0, "llm_chunks": 0, "tts_requests": 0}
}

SDK_CONTENT_PATTERNS = ["speech_", "livekit", "object at 0x"]
_FUNCTION_PATTERN = re.compile(r'\b(ticket|create|quote|finalize|price|email|name|phone|address|edit)\b', re.IGNORECASE)
_SDK_ID_RE = re.compile(r"^(speech_[0-9a-fA-F]+|speech[a-f0-9]{6,}|^voice_[0-9a-zA-Z_-]+|^speechhandle\b|^<speechhandle)", re.IGNORECASE)
_SHORT_TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-]{1,20}$")
_HEX_LIKE_RE = re.compile(r"^[0-9a-f]{6,}$", re.IGNORECASE)

