"""Everything that calls Claude lives here, so prompts and model settings stay in one place."""

from .extraction import extract_tickets
from .speaker_id import apply_names, identify_speakers
from .structured import StructuredOutputError, call_with_schema

__all__ = [
    "StructuredOutputError",
    "apply_names",
    "call_with_schema",
    "extract_tickets",
    "identify_speakers",
]
