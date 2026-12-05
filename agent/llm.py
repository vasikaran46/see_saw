
import os
from dotenv import load_dotenv
from adaption import Adaption

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / "sentinel-backend" / ".env"

load_dotenv(ENV_PATH)

API_KEY = os.getenv("ADAPTION_API_KEY")

PRIMARY_MODEL = os.getenv(
    "LLM_PRIMARY_MODEL", "glm-5.2"
)

FALLBACK_MODEL = os.getenv(
    "LLM_FALLBACK_MODEL", "deepseek-v4-flash"
)

if not API_KEY:
    raise RuntimeError("ADAPTION_API_KEY is missing")

client = Adaption(
    api_key=API_KEY,
    timeout=60.0,
    max_retries=2
)

def chat_completion(messages, tools=None):
    """Call the primary model, then fall back if it fails."""

    models_to_try = [PRIMARY_MODEL]

    if FALLBACK_MODEL != PRIMARY_MODEL:
        models_to_try.append(FALLBACK_MODEL)

    last_error = None

    for model in models_to_try:
        try:
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                "max_completion_tokens": 2000,
                "reasoning_effort": "high",
            }

            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            response = client.chat.completions.create(**kwargs)

            return response.choices[0].message, model

        except Exception as error:
            print(f"LLM error with {model}: {error}")
            last_error = error

    raise RuntimeError(
        f"All configured LLM models failed: {last_error}"
    )

def list_available_models():
    """Return models available to the configured API key."""

    response = client.models.list(type="hosted")

    return [model.id for model in response.data]