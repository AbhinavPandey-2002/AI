import concurrent.futures
from typing import List

import google.generativeai as genai
from slib.logging_module import get_logger

logger = get_logger(__name__)

DEFAULT_GEN_TIMEOUT = 15  


class GeminiClient:


    SUPPORTED_MODEL_FALLBACK = [
        "models/gemini-1.5-pro",
        "models/gemini-1.5-flash",
        "models/gemini-2.0-flash-exp",
        "models/gemini-2.0-flash",
    ]

    def __init__(self, api_key: str, model_name: str, temperature: float = 0.4, max_tokens: int = 2048):
        if not api_key:
            raise ValueError("api_key required for GeminiClient")

        genai.configure(api_key=api_key)
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens

        
        try:
            models = [m.name for m in genai.list_models()]
            if models and model_name not in models:
                logger.warning(
                    "Selected model '%s' not found in remote list; available examples: %s",
                    model_name,
                    ", ".join(models[:8]),
                )
        except Exception:
            logger.debug(
                "Could not fetch model list from Gemini API (continuing without strict validation)",
                exc_info=True,
            )

    def generate(self, prompt: str, timeout: int = DEFAULT_GEN_TIMEOUT, **overrides) -> str:
     

        def _call():
            
            model = genai.GenerativeModel(self.model_name)
            
            gen_cfg = genai.types.GenerationConfig(
                temperature=overrides.get("temperature", self.temperature),
                max_output_tokens=overrides.get("max_tokens", self.max_tokens),
            )
            resp = model.generate_content(prompt, generation_config=gen_cfg)
            
            return getattr(resp, "text", str(resp))

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            fut = ex.submit(_call)
            try:
                return fut.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                logger.error("Gemini generation timed out after %s seconds", timeout)
                return "Error: generation timed out"
            except Exception as e:
                logger.exception("Generation error from GeminiClient")
                return f"Error: {e}"

    def list_models(self) -> List[str]:
      
        try:
            models = []
            for m in genai.list_models():
            
                if getattr(m, "supports_generation", False) or any(
                    "generate" in str(method).lower() for method in getattr(m, "supported_generation_methods", [])
                ):
                    models.append(m.name)
            if not models:
                
                return [m.name for m in genai.list_models()]
            return models
        except Exception:
            logger.warning("Falling back to static Gemini model list", exc_info=True)
            return self.SUPPORTED_MODEL_FALLBACK
