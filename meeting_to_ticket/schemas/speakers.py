"""Claude's guess of who each generic speaker label really is."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SpeakerGuess(BaseModel):
    label: str = Field(description="The generic label exactly as in the transcript, e.g. 'Speaker A'")
    name: str | None = Field(description="The person's first name, or null if not sure")
    evidence: str = Field(description="One short sentence explaining the clue used")


class SpeakerMap(BaseModel):
    speakers: list[SpeakerGuess]

    def as_dict(self) -> dict[str, str]:
        """Only the confident matches: {'Speaker A': 'Priya', ...}."""
        return {s.label: s.name for s in self.speakers if s.name}
