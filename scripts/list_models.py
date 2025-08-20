import sys, os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()  

from gemini_client import GeminiClient
from config import Config

if not Config.GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY is not set. Please check your .env file.")

client = GeminiClient(
    api_key=Config.GOOGLE_API_KEY,
    model_name=Config.GEMINI_MODEL
)

print("Available Gemini models:")
for model in client.list_models():
    print(f"- {model}")
