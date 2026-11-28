"""Small Ollama chat client with clear failure types. Local only, no cloud API."""
import json

import httpx

from app.core.config import settings


class OllamaError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def make_client():
    return httpx.Client(
        base_url=settings.ollama_url,
        timeout=httpx.Timeout(settings.ollama_timeout_s, connect=3.0),
    )


def chat_json(messages, schema):
    """Ask the local model for JSON that matches `schema`. Returns (parsed, meta)."""
    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
        "format": schema,  # constrained structured output
        "keep_alive": "10m",
        "options": {"temperature": 0, "seed": 0, "num_predict": 300, "num_ctx": 3072},
    }
    try:
        with make_client() as client:
            resp = client.post("/api/chat", json=payload)
    except httpx.TimeoutException as exc:
        raise OllamaError("ollama_timeout", f"The local model did not answer within {settings.ollama_timeout_s:.0f} seconds.") from exc
    except httpx.TransportError as exc:
        raise OllamaError("ollama_unavailable", "Ollama is not reachable. Start it and try again.") from exc

    if resp.status_code == 404:
        raise OllamaError("ollama_model_missing", f"The model '{settings.ollama_model}' is not installed in Ollama.")
    if resp.status_code >= 400:
        raise OllamaError("ollama_error", f"Ollama returned HTTP {resp.status_code}.")

    try:
        data = resp.json()
        parsed = json.loads(data["message"]["content"])
    except (ValueError, KeyError, TypeError) as exc:
        raise OllamaError("invalid_output", "The local model returned output that is not valid JSON.") from exc
    if not isinstance(parsed, dict):
        raise OllamaError("invalid_output", "The local model returned an unexpected JSON shape.")
    meta = {
        "eval_count": data.get("eval_count"),
        "prompt_eval_count": data.get("prompt_eval_count"),
        "total_duration_ms": int(data["total_duration"] / 1e6) if isinstance(data.get("total_duration"), (int, float)) else None,
    }
    return parsed, meta
