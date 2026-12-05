"""Map generic labels ('Speaker A') to real names, using clues in the conversation.

Only needed for the audio path; Teams/Zoom transcripts already contain names.
Unsure speakers keep their label, so a person can fix them on the review screen.
"""

from __future__ import annotations

import logging
from typing import Any

from ..schemas import SpeakerMap, Transcript
from .prompts import SPEAKER_ID_PROMPT
from .structured import call_with_schema

logger = logging.getLogger(__name__)


def identify_speakers(transcript: Transcript, *, client: Any | None = None) -> SpeakerMap:
    prompt = SPEAKER_ID_PROMPT.format(
        labels=", ".join(transcript.speakers),
        transcript=transcript.as_text(),
    )
    speaker_map = call_with_schema(
        prompt=prompt,
        schema=SpeakerMap,
        tool_name="save_speaker_names",
        tool_description="Save the real name (or null) for each generic speaker label.",
        max_tokens=800,
        client=client,
    )
    logger.info("Speaker names: %s", speaker_map.as_dict() or "none identified")
    return speaker_map


def apply_names(transcript: Transcript, speaker_map: SpeakerMap) -> Transcript:
    """Return a copy of the transcript with confident names swapped in."""
    names = speaker_map.as_dict()
    turns = [turn.model_copy(update={"speaker": names.get(turn.speaker, turn.speaker)}) for turn in transcript.turns]
    return transcript.model_copy(update={"turns": turns})
