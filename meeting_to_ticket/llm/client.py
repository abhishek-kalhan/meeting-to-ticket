"""One shared Anthropic client for the whole app."""

from __future__ import annotations

from functools import lru_cache

from anthropic import Anthropic

from ..config import get_settings


@lru_cache
def get_client() -> Anthropic:
    return Anthropic(api_key=get_settings().require_anthropic_key())
