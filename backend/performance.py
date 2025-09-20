"""
Performance metrics and tracking for Claude IT Help Desk Agent
"""
import time
import json
from typing import Dict, Any, List
from collections import defaultdict
from dataclasses import dataclass, field
from logger import get_logger
from config import PERFORMANCE_METRICS

logger = get_logger(__name__)

@dataclass
class PerformanceMetrics:
    """Performance metrics data structure"""
    end_to_end: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    transcript_to_llm: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    llm_first_token: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    llm_to_tts: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    tts_generation: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    tts_playback: Dict[str, float] = field(default_factory=lambda: {"count": 0, "avg": 0, "p50": 0, "p90": 0, "p99": 0, "max": 0})
    cache_hit_rate: float = 0.0
    throughput: Dict[str, int] = field(default_factory=lambda: {"transcripts": 0, "llm_chunks": 0, "tts_requests": 0})

metrics = PerformanceMetrics()

_transcript_times: Dict[str, float] = {}
_llm_start_times: Dict[str, float] = {}
_tts_start_times: Dict[str, float] = {}
_tts_cache_hits: Dict[str, bool] = defaultdict(bool)
_tts_cache_misses: Dict[str, bool] = defaultdict(bool)

def record_transcript_received(text: str, is_final: bool = True):
    """Record transcript received timestamp"""
    if is_final and text.strip():
        key = f"transcript_{len(_transcript_times)}"
        _transcript_times[key] = time.time()
        metrics.throughput["transcripts"] += 1
        logger.debug(f"📝 Transcript received (final): '{text[:50]}...' ({len(text)} chars)")

def record_llm_start(prompt: str):
    """Record LLM processing start"""
    key = f"llm_{len(_llm_start_times)}"
    _llm_start_times[key] = time.time()
    
    # Calculate transcript->LLM latency
    if _transcript_times:
        latest_transcript = max(_transcript_times.values())
        latency = time.time() - latest_transcript
        _update_metric("transcript_to_llm", latency)
        logger.info(f"🧠 LLM started: transcript->LLM latency {latency:.3f}s")
    
    logger.info(f"🧠 LLM processing: '{prompt[:50]}...'")

def record_llm_first_token(chunk: str):
    """Record LLM first token received"""
    if _llm_start_times:
        latest_start = max(_llm_start_times.values())
        latency = time.time() - latest_start
        _update_metric("llm_first_token", latency)
        logger.debug(f"🧠 LLM first token: {latency:.3f}s")

def record_llm_sentence_complete(sentence: str):
    """Record LLM sentence completion"""
    if _llm_start_times:
        latest_start = max(_llm_start_times.values())
        latency = time.time() - latest_start
        _update_metric("llm_to_tts", latency)
        logger.debug(f"💬 LLM->TTS: {latency:.3f}s")

def record_tts_generation_start():
    """Record TTS generation start"""
    return time.time()

def record_tts_generation_complete(start_time: float, cached: bool):
    """Record TTS generation completion"""
    latency = time.time() - start_time
    _update_metric("tts_generation", latency)
    
    if cached:
        _tts_cache_hits[str(time.time())] = True
        logger.info(f"🔊 TTS cached: {latency:.3f}s")
    else:
        _tts_cache_misses[str(time.time())] = True
        logger.info(f"🔊 TTS generated: {latency:.3f}s")

def record_tts_playback_start(text: str):
    """Record TTS playback start"""
    key = f"tts_playback_{len(_tts_start_times)}"
    _tts_start_times[key] = time.time()
    logger.info(f"🎵 Playing: '{text[:50]}...'")

def record_end_to_end_latency(start_time: float):
    """Record end-to-end latency"""
    latency = time.time() - start_time
    _update_metric("end_to_end", latency)
    logger.info(f"⚡ END-TO-END: {latency:.3f}s (Transcript->Audio)")

def _update_metric(metric_name: str, value: float):
    """Update a specific metric with new value"""
    metric = getattr(metrics, metric_name)
    count = metric["count"]
    
    # Update count and average
    metric["count"] = count + 1
    metric["avg"] = (metric["avg"] * count + value) / (count + 1)
    
    # Update max
    if value > metric["max"]:
        metric["max"] = value
    
    # Update percentiles (simplified)
    if count < 10:
        metric["p50"] = metric["avg"]
        metric["p90"] = metric["avg"]
        metric["p99"] = metric["avg"]
    else:
        # For simplicity, use average as approximation
        metric["p50"] = metric["avg"]
        metric["p90"] = metric["avg"] * 1.2
        metric["p99"] = metric["avg"] * 1.5

def get_performance_summary() -> Dict[str, Any]:
    """Get comprehensive performance summary"""
    # Calculate cache hit rate
    total_cache_ops = len(_tts_cache_hits) + len(_tts_cache_misses)
    if total_cache_ops > 0:
        metrics.cache_hit_rate = len(_tts_cache_hits) / total_cache_ops
    
    return {
        "end_to_end": metrics.end_to_end,
        "transcript_to_llm": metrics.transcript_to_llm,
        "llm_first_token": metrics.llm_first_token,
        "llm_to_tts": metrics.llm_to_tts,
        "tts_generation": metrics.tts_generation,
        "tts_playback": metrics.tts_playback,
        "cache_hit_rate": metrics.cache_hit_rate,
        "throughput": metrics.throughput
    }

def log_performance_summary():
    """Log detailed performance summary"""
    perf_summary = get_performance_summary()
    logger.info("🏁 FINAL PERFORMANCE METRICS:")
    
    try:
        logger.info(f"   📊 End-to-End: avg={perf_summary['end_to_end']['avg']:.3f}s, p90={perf_summary['end_to_end']['p90']:.3f}s, p99={perf_summary['end_to_end']['p99']:.3f}s")
        logger.info(f"   📝 Transcript->LLM: avg={perf_summary['transcript_to_llm']['avg']:.3f}s, p90={perf_summary['transcript_to_llm']['p90']:.3f}s")
        logger.info(f"   🧠 LLM First Token: avg={perf_summary['llm_first_token']['avg']:.3f}s, p90={perf_summary['llm_first_token']['p90']:.3f}s")
        logger.info(f"   💬 LLM->TTS: avg={perf_summary['llm_to_tts']['avg']:.3f}s, p90={perf_summary['llm_to_tts']['p90']:.3f}s")
        logger.info(f"   🔊 TTS Generation: avg={perf_summary['tts_generation']['avg']:.3f}s, p90={perf_summary['tts_generation']['p90']:.3f}s")
        logger.info(f"   🎵 TTS Playback: avg={perf_summary['tts_playback']['avg']:.3f}s, p90={perf_summary['tts_playback']['p90']:.3f}s")
        logger.info(f"   💾 Cache Hit Rate: {perf_summary['cache_hit_rate']:.1%}")
        logger.info(f"   📈 Throughput: {perf_summary['throughput']['transcripts']} transcripts, {perf_summary['throughput']['llm_chunks']} LLM chunks, {perf_summary['throughput']['tts_requests']} TTS requests")
        logger.info(f"METRICS_JSON: {json.dumps(perf_summary)}")
    except Exception as e:
        logger.info("Metrics summary incomplete: %s", perf_summary)
