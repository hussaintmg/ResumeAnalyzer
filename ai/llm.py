from __future__ import annotations

import json
import os

from dotenv import load_dotenv


DEFAULT_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-2.5-pro",
]


def get_llms():
    """Create Gemini chat models through LangChain in configured fallback order."""
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key.strip().lower() in {"your_gemini_api_key_here", "your_actual_gemini_api_key"}:
        return []

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError:
        return []

    models = parse_model_list(os.getenv("GEMINI_MODEL", ""))
    timeout_seconds = float(os.getenv("GEMINI_MODEL_TIMEOUT", "12"))
    return [
        (
            model,
            ChatGoogleGenerativeAI(
                model=model,
                google_api_key=api_key,
                temperature=0.2,
                convert_system_message_to_human=True,
                request_timeout=timeout_seconds,
                retries=1,
            ),
        )
        for model in models
    ]


def parse_model_list(raw_value: str) -> list[str]:
    """Accept JSON lists, comma-separated strings, or one model name from .env."""
    raw_value = (raw_value or "").strip()
    if not raw_value:
        return DEFAULT_MODELS

    parsed: object
    try:
        parsed = json.loads(raw_value)
    except json.JSONDecodeError:
        parsed = raw_value

    if isinstance(parsed, list):
        models = [str(item).strip() for item in parsed if str(item).strip()]
    else:
        models = [item.strip().strip('"').strip("'") for item in str(parsed).split(",") if item.strip()]

    unique_models = []
    for model in models:
        if model not in unique_models:
            unique_models.append(model)
    return unique_models or DEFAULT_MODELS
