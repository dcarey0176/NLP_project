"""Thin wrapper around the local Ollama chat API, shared by every condition (B0, B1, T1).

Every call returns the raw text plus the token counts Ollama reports (prompt_eval_count, eval_count),
wall-clock seconds and model-load seconds, so cost and latency are logged the same way for all systems.
"""
import ctypes
import sys
import time

import requests

OLLAMA_URL = "http://localhost:11434/api/chat"


def keep_system_awake():
    """Ask Windows not to idle-sleep while this process runs (no settings are changed; ends with the process)."""
    if sys.platform == "win32":
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def chat(model, prompt, options, fmt=None, timeout=900, keep_alive="30m"):
    """One chat call. fmt='json' turns on Ollama's JSON output mode. Raises on HTTP/connection errors."""
    payload = {"model": model, "stream": False, "options": options, "keep_alive": keep_alive,
               "messages": [{"role": "user", "content": prompt}]}
    if fmt:
        payload["format"] = fmt
    t0 = time.perf_counter()
    r = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
    r.raise_for_status()
    d = r.json()
    return {"model": model,
            "text": d["message"]["content"],
            "prompt_tokens": d.get("prompt_eval_count", 0),
            "gen_tokens": d.get("eval_count", 0),
            "done_reason": d.get("done_reason"),
            "wall_s": round(time.perf_counter() - t0, 3),
            "load_s": round(d.get("load_duration", 0) / 1e9, 3)}


def chat_with_retry(model, prompt, options, fmt=None, timeout=900, retries=1):
    """Retry a failed HTTP call `retries` times. Returns (result or None, error string or None, attempts, failed_s).

    failed_s is the wall-clock time spent in failed attempts, so the caller can count it (A3 feedback: time and
    tokens are accumulated over failed, intermediate and successful calls). Ollama returns no token counts for a
    failed request, so failed attempts add time but no tokens.
    """
    err, failed_s = None, 0.0
    for attempt in range(1, retries + 2):
        t0 = time.perf_counter()
        try:
            return chat(model, prompt, options, fmt=fmt, timeout=timeout), err, attempt, round(failed_s, 3)
        except Exception as e:  # failed call: logged, and scored as incorrect if every attempt fails
            err = repr(e)
            failed_s += time.perf_counter() - t0
    return None, err, retries + 1, round(failed_s, 3)
