import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

import traceback
from gemini_client import GeminiClient

key = os.getenv("GOOGLE_API_KEY")
model = os.getenv("GEMINI_MODEL", "models/gemini-1.5-pro")

print("GOOGLE_API_KEY present:", bool(key))
print("Using model:", model)

if not key:
    print("No GOOGLE_API_KEY found in environment. Exiting.")
    sys.exit(1)

client = GeminiClient(api_key=key, model_name=model)

try:
    print("Listing models (first 10):")
    print(client.list_models()[:10])
except Exception:
    traceback.print_exc()

try:
    print("Generating short test reply (timeout applies):")
    resp = client.generate("Say hello in a single sentence.")
    print("Generation result:", resp)
except Exception:
    traceback.print_exc()
