"""App settings, read from environment variables (a .env file during development).

Keeping every setting here means the rest of the code never calls os.getenv directly,
and changing a model name or retry count is a one-line change in .env.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

DEFAULT_CLAUDE_MODEL = "claude-haiku-5-5"


class ConfigError(RuntimeError):
    """A required setting (usually an API key) is missing."""


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str | None
    assemblyai_api_key: str | None
    claude_model: str
    max_retries: int

    def require_anthropic_key(self) -> str:
        if not self.anthropic_api_key:
            raise ConfigError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")
        return self.anthropic_api_key

    def require_assemblyai_key(self) -> str:
        if not self.assemblyai_api_key:
            raise ConfigError("ASSEMBLYAI_API_KEY is not set. Add it to your .env file.")
        return self.assemblyai_api_key


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings(
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        # ASSEMBLY_AI_KEY is the older name used in this project's first .env; both work.
        assemblyai_api_key=os.getenv("ASSEMBLYAI_API_KEY") or os.getenv("ASSEMBLY_AI_KEY"),
        claude_model=os.getenv("CLAUDE_MODEL", DEFAULT_CLAUDE_MODEL),
        max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
    )
