from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv

try:
    from google import genai as genai_new
except Exception:  # pragma: no cover - import depends on installed SDK
    genai_new = None

try:
    import google.generativeai as genai_old
except Exception:  # pragma: no cover - import depends on installed SDK
    genai_old = None


load_dotenv()


def generate_text(prompt: str) -> str:
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    # Try old SDK (google-generativeai) - it's more stable and already installed
    if genai_old is not None:
        return _generate_with_old_sdk(api_key, prompt)
    
    # Try new SDK (google-genai) as fallback
    if genai_new is not None:
        return _generate_with_new_sdk(api_key, prompt)

    raise RuntimeError(
        "No Gemini SDK available. Ensure 'google-generativeai' is installed."
    )


def _generate_with_new_sdk(api_key: str, prompt: str) -> str:
    if genai_new is None:
        raise RuntimeError("google-genai SDK not installed.")

    client = genai_new.Client(api_key=api_key)
    response = client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
    text = getattr(response, "text", "") or ""
    return text.strip()


def _list_available_models(api_key: str) -> list[str]:
    """Dynamically discover available models using ListModels API."""
    if genai_old is None:
        return []
    
    try:
        genai_old.configure(api_key=api_key)
        models = genai_old.list_models()
        available = []
        for model in models:
            # Filter for text generation models that support generateContent
            if "generateContent" in model.supported_generation_methods:
                available.append(model.name.replace("models/", ""))
        return available
    except Exception as e:
        import sys
        print(f"ListModels API failed: {e}", file=sys.stderr)
        return []


def _generate_with_old_sdk(api_key: str, prompt: str) -> str:
    if genai_old is None:
        raise RuntimeError("google-generativeai SDK not installed.")

    genai_old.configure(api_key=api_key)
    
    # Dynamically discover available models
    model_names = _list_available_models(api_key)
    
    # Fall back to hardcoded list if discovery fails
    if not model_names:
        import sys
        print("Model discovery failed, using fallback list", file=sys.stderr)
        model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
    
    last_error = None
    for model_name in model_names:
        try:
            model = genai_old.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            return text.strip()
        except Exception as e:
            last_error = e
            # Log which model failed
            import sys
            print(f"Model {model_name} failed: {e}", file=sys.stderr)
            continue
    
    # If all models failed, raise the last error with context
    if last_error:
        raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")
    raise RuntimeError("No available models in google-generativeai SDK.")