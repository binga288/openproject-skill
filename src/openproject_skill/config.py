"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    host: str
    api_token: str
    default_project: str = ""
    max_results: int = 50
    max_file_size: int = 52_428_800  # 50 MB

    @property
    def base_url(self) -> str:
        host = self.host.rstrip("/")
        if not host.startswith("http"):
            host = f"https://{host}"
        return f"{host}/api/v3"


_cfg: Config | None = None


def get_config() -> Config:
    """Return the singleton Config, creating it on first call."""
    global _cfg
    if _cfg is not None:
        return _cfg

    # Load .env from skill directory (src/openproject_skill/ is two levels below baseDir)
    # Use override=True to ensure .env values take precedence over shell env vars
    skill_base = Path(__file__).resolve().parent.parent.parent
    load_dotenv(skill_base / ".env", override=True)

    host = os.environ.get("OP_HOST", "")
    api_token = os.environ.get("OP_API_TOKEN", "")

    missing = []
    if not host:
        missing.append("OP_HOST")
    if not api_token:
        missing.append("OP_API_TOKEN")
    if missing:
        print(f"ERROR: Missing required env var(s): {', '.join(missing)}. See .env.example", file=sys.stderr)
        sys.exit(1)

    _cfg = Config(
        host=host,
        api_token=api_token,
        default_project=os.environ.get("OP_DEFAULT_PROJECT", ""),
        max_results=int(os.environ.get("OP_MAX_RESULTS", "50")),
        max_file_size=int(os.environ.get("OP_MAX_FILE_SIZE", "52428800")),
    )
    return _cfg


def reset_config() -> None:
    """Reset the cached config (used in tests)."""
    global _cfg
    _cfg = None
