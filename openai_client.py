import concurrent.futures
from typing import Optional
import os
from slib.logging_module import get_logger

logger = get_logger(__name__)

try:
    from openai import OpenAI   
except Exception:
    OpenAI = None

DEFAULT_OPENAI_TIMEOUT = 15  

class OpenAIClient:
    def __init__(self, api_key: Optional[str], model: str = "gpt-4o", temperature: float = 0.7, max_tokens: int = 1024):
        if OpenAI is None:
            raise RuntimeError("openai package not available or incompatible")
        if not api_key:
            raise ValueError("api_key required for OpenAIClient")
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def _call_create(self, prompt: str):
        messages = [{"role": "user", "content": prompt}]
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        try:
            return resp.choices[0].message.content
        except Exception:
            return str(resp)

    def generate(self, prompt: str, timeout: int = DEFAULT_OPENAI_TIMEOUT) -> str:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            fut = ex.submit(self._call_create, prompt)
            try:
                return fut.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                logger.error("OpenAI generation timed out after %s seconds", timeout)
                return "Error: OpenAI generation timed out"
            except Exception as e:
                logger.exception("OpenAI generate error")
                return f"Error: {e}"
