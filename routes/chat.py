import os
import time
from flask import Blueprint, request, jsonify
from slib.logging_module import get_logger
from config import Config
from gemini_client import GeminiClient
from openai_client import OpenAIClient  

logger = get_logger(__name__)
chat_bp = Blueprint("chat", __name__)

GEMINI_KEY = Config.GOOGLE_API_KEY
GEMINI_MODEL = Config.GEMINI_MODEL
GEMINI_TEMP = Config.GEMINI_TEMPERATURE
GEMINI_MAX = Config.GEMINI_MAX_TOKENS

OPENAI_KEY = os.getenv("OPENAI_API_KEY") or None
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_TEMP = float(os.getenv("OPENAI_TEMPERATURE", 0.7))
OPENAI_MAX = int(os.getenv("OPENAI_MAX_TOKENS", 1024))

_gemini_client = None
_openai_client = None

def get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        if not GEMINI_KEY:
            raise RuntimeError("GOOGLE_API_KEY not set")
        _gemini_client = GeminiClient(api_key=GEMINI_KEY, model_name=GEMINI_MODEL, temperature=GEMINI_TEMP, max_tokens=GEMINI_MAX)
    return _gemini_client

def get_openai_client():
    global _openai_client
    if _openai_client is None:
        if not OPENAI_KEY:
            raise RuntimeError("OPENAI_API_KEY not set")
        _openai_client = OpenAIClient(api_key=OPENAI_KEY, model=OPENAI_MODEL, temperature=OPENAI_TEMP, max_tokens=OPENAI_MAX)
    return _openai_client


_gemini_down_until = 0
DEFAULT_GEMINI_DOWN_SECONDS = int(os.getenv("GEMINI_DOWN_SECONDS", "60"))

def mark_gemini_down(seconds: int = None):
    global _gemini_down_until
    _gemini_down_until = time.time() + (seconds if seconds is not None else DEFAULT_GEMINI_DOWN_SECONDS)
    logger.warning("Marking Gemini down until %s (for %s s)", _gemini_down_until, seconds or DEFAULT_GEMINI_DOWN_SECONDS)

def gemini_is_available() -> bool:
    return time.time() >= _gemini_down_until

def is_quota_or_rate_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(k in msg for k in ("quota", "rate limit", "429", "quota exceeded", "exceeded"))

@chat_bp.route("/query", methods=["POST"])
def query():
    body = request.get_json(force=True) or {}
    logger.info("Received /chat/query body: %s", body)
    prompt = body.get("prompt")
    if not prompt:
        return jsonify({"error": "Prompt required"}), 400

    
    if gemini_is_available() and GEMINI_KEY:
        try:
            logger.info("Attempting Gemini generation (model=%s)", GEMINI_MODEL)
            gemini = get_gemini_client()
            text = gemini.generate(prompt)  
            logger.info("Gemini returned len=%s", len(text) if text else 0)
            
            if isinstance(text, str) and text.startswith("Error:"):
                logger.warning("Gemini returned error string: %s", text)
                
                if is_quota_or_rate_error(text):
                    mark_gemini_down()
                
            else:
                return jsonify({"provider": "gemini", "response": text}), 200
        except Exception as ge:
            logger.exception("Gemini exception")
            if is_quota_or_rate_error(ge):
                mark_gemini_down()
            

    
    if OPENAI_KEY:
        try:
            logger.info("Attempting OpenAI fallback generation")
            openai_client = get_openai_client()
            text = openai_client.generate(prompt)
            logger.info("OpenAI returned len=%s", len(text) if text else 0)
            return jsonify({"provider": "openai", "response": text}), 200
        except Exception as oe:
            logger.exception("OpenAI generation failed")
            return jsonify({"error": "Both providers failed", "detail": str(oe)}), 502

    logger.error("No provider available to generate a response")
    return jsonify({"error": "No provider available"}), 503
