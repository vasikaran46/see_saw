import logging
import os
from pathlib import Path

from adaption import Adaption
from dotenv import load_dotenv

logger = logging.getLogger("sentinel.llm")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / "sentinel-backend" / ".env")

PRIMARY_MODEL = os.getenv("LLM_PRIMARY_MODEL", "glm-5.2")
FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "deepseek-v4-flash")

_client: Adaption | None = None


def _get_client() -> Adaption:
    global _client
    api_key = os.getenv("ADAPTION_API_KEY")
    if not api_key:
        raise RuntimeError("ADAPTION_API_KEY is missing")
    if _client is None:
        _client = Adaption(
            api_key=api_key,
            timeout=60.0,
            max_retries=2,
        )
    return _client


def chat_completion(messages, tools=None):
    """Call the primary model, then fall back if it fails."""

    client = _get_client()
    primary = os.getenv("LLM_PRIMARY_MODEL", PRIMARY_MODEL)
    fallback = os.getenv("LLM_FALLBACK_MODEL", FALLBACK_MODEL)
    models_to_try = [primary]

    if fallback != primary:
        models_to_try.append(fallback)

    last_error = None

    for model in models_to_try:
        try:
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                "max_completion_tokens": 8192,
                "reasoning_effort": "medium",
            }

            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            response = client.chat.completions.create(**kwargs)

            return response.choices[0].message, model

        except Exception as error:
            logger.warning("LLM error with %s: %s", model, error)
            last_error = error

    raise RuntimeError(
        f"All configured LLM models failed: {last_error}"
    )


def list_available_models():
    """Return models available to the configured API key."""

    response = _get_client().models.list(type="hosted")

    return [model.id for model in response.data]
