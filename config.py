import os
from dotenv import load_dotenv


load_dotenv()

class Config:
    OPENAI_API_KEY     = os.getenv("OPENAI_API_KEY")
    GOOGLE_API_KEY     = os.getenv("GOOGLE_API_KEY")
    GEMINI_MODEL       = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    GEMINI_TEMPERATURE = float(os.getenv("GEMINI_TEMPERATURE", "0.4"))
    GEMINI_MAX_TOKENS  = int(os.getenv("GEMINI_MAX_TOKENS", "2048"))
    FLASK_HOST         = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT         = int(os.getenv("FLASK_PORT", "8502"))
    FLASK_DEBUG        = os.getenv("FLASK_DEBUG", "false").lower() == "true"
