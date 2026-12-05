"""Load a transcript from any supported input: audio, a .vtt export, or a saved JSON file."""

from __future__ import annotations

import json
from pathlib import Path

from ..schemas import Transcript, TranscriptSource, Turn
from .audio import AUDIO_EXTENSIONS, TranscriptionError, transcribe_audio
from .vtt import parse_vtt, read_vtt

__all__ = [
    "AUDIO_EXTENSIONS",
    "TranscriptionError",
    "UnsupportedInputError",
    "load_transcript",
    "parse_vtt",
    "read_vtt",
    "save_transcript",
    "transcribe_audio",
]


class UnsupportedInputError(ValueError):
    """The input file type is not one we know how to read."""


def load_transcript(path: str | Path, *, speakers_expected: int | None = None) -> Transcript:
    """Pick the right reader based on the file extension."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".vtt":
        return read_vtt(path)
    if suffix == ".json":
        return _read_json(path)
    if suffix in AUDIO_EXTENSIONS:
        return transcribe_audio(path, speakers_expected=speakers_expected)

    supported = ", ".join(sorted({".vtt", ".json", *AUDIO_EXTENSIONS}))
    raise UnsupportedInputError(f"Can't read '{suffix}' files. Supported: {supported}")


def save_transcript(transcript: Transcript, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(transcript.model_dump_json(indent=2), encoding="utf-8")
    return path


def _read_json(path: Path) -> Transcript:
    """Accept a saved Transcript, or a plain list of turns (the Day 2 format)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return Transcript(source=TranscriptSource.JSON, turns=[Turn.model_validate(t) for t in data])
    return Transcript.model_validate(data)
