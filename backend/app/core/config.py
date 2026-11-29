"""Settings read from environment variables (with safe defaults)."""
import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@dataclass
class Settings:
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b-instruct"
    ollama_timeout_s: float = 120.0
    project_root: Path = PROJECT_ROOT
    db_path: Path = PROJECT_ROOT / "data" / "jobshield.db"


def _env(name, default, cast=str):
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return cast(value)
    except ValueError:
        return default


def load_settings():
    return Settings(
        ollama_url=_env("OLLAMA_URL", Settings.ollama_url).rstrip("/"),
        ollama_model=_env("OLLAMA_MODEL", Settings.ollama_model),
        ollama_timeout_s=_env("OLLAMA_TIMEOUT_S", Settings.ollama_timeout_s, float),
        db_path=Path(_env("JOBSHIELD_DB", str(Settings.db_path))),
    )


settings = load_settings()
