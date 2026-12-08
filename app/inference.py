# Waffler inference gateway — provider-independent assistant identity.
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL_CATALOG = [
    {
        "id": "openrouter/free",
        "name": "Model — Waffler",
        "description": "Waffler assistant powered by the configured AI model provider.",
        "provider": "OpenRouter",
        "tier": "Free",
    },
    {
        "id": "nvidia/nemotron-3.5-lightning:free",
        "name": "Nemotron 3.5 Lightning",
        "description": "NVIDIA mixture-of-experts model · 3B active parameters.",
        "provider": "NVIDIA via OpenRouter",
        "tier": "Free",
    },
]
DEFAULT_MODEL = "openrouter/free"
ALLOWED_MODELS = {item["id"]: item for item in MODEL_CATALOG}


class InferenceError(Exception):
    pass


def complete_chat(messages, model_id):
    if model_id not in ALLOWED_MODELS:
        raise InferenceError("That model is not currently available.")

    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise InferenceError("The AI provider key is not configured on the server.")

    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1200,
    }
    req = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://waffler.click",
            "X-Title": "Waffler — The AI That Clicks With Everyone",
        },
        method="POST",
    )

    try:
        with urlopen(req, timeout=100) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise InferenceError(
            "The selected AI model could not complete this request. Please try again in a moment."
        ) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise InferenceError(
            "The AI service could not be reached just now. Please try again."
        ) from exc
    except (json.JSONDecodeError, KeyError, TypeError, IndexError) as exc:
        raise InferenceError(
            "The AI service returned an unexpected response. Please try again."
        ) from exc

    choices = result.get("choices") or []
    if not choices:
        raise InferenceError("The AI model returned an empty response. Please try again.")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(
            part.get("text", "") for part in content if isinstance(part, dict)
        )
    if not isinstance(content, str) or not content.strip():
        raise InferenceError("The AI model returned an empty response. Please try again.")
    return content.strip(), result.get("model", model_id)
