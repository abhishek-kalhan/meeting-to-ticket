"""A transcript is a list of speaker turns, whatever source it came from."""

from __future__ import annotations

import re
from enum import Enum

from pydantic import BaseModel, Field

# Labels produced by speaker diarization, e.g. "Speaker A" (no real names yet).
GENERIC_SPEAKER = re.compile(r"Speaker [A-Z]+")


class TranscriptSource(str, Enum):
    AUDIO = "audio"  # transcribed from an audio file (AssemblyAI)
    VTT = "vtt"      # exported transcript from Teams / Zoom / Meet
    JSON = "json"    # a transcript saved earlier by this app


class Turn(BaseModel):
    """One uninterrupted stretch of speech by one person."""

    speaker: str
    text: str
    start_ms: int | None = None
    end_ms: int | None = None


class Transcript(BaseModel):
    source: TranscriptSource
    turns: list[Turn] = Field(default_factory=list)

    @property
    def speakers(self) -> list[str]:
        """Unique speaker labels, in the order they first speak."""
        return list(dict.fromkeys(t.speaker for t in self.turns))

    def has_generic_speakers(self) -> bool:
        """True when speakers are labels like 'Speaker A' rather than real names."""
        return bool(self.turns) and all(GENERIC_SPEAKER.fullmatch(t.speaker) for t in self.turns)

    def as_text(self) -> str:
        """Plain 'Speaker: text' lines, the format we send to Claude."""
        return "\n".join(f"{t.speaker}: {t.text}" for t in self.turns)
