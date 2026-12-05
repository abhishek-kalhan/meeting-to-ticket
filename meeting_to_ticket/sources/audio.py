"""Audio file -> Transcript, using AssemblyAI with speaker labels (diarization).

Uses AssemblyAI's async API through the SDK, because the faster sync API does not
return speaker labels. Speakers come back as 'Speaker A', 'Speaker B', ...; real names
are worked out later by Claude (llm/speaker_id.py).
"""

from __future__ import annotations

import logging
from pathlib import Path

import assemblyai as aai

from ..config import get_settings
from ..schemas import Transcript, TranscriptSource, Turn

logger = logging.getLogger(__name__)

AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".mp4", ".ogg", ".flac", ".webm"}


class TranscriptionError(RuntimeError):
    """AssemblyAI could not transcribe the file."""


def transcribe_audio(path: str | Path, *, speakers_expected: int | None = None) -> Transcript:
    aai.settings.api_key = get_settings().require_assemblyai_key()

    config = aai.TranscriptionConfig(
        speaker_labels=True,
        speakers_expected=speakers_expected,  # None = let the model decide
    )

    logger.info("Transcribing %s with AssemblyAI...", path)
    result = aai.Transcriber().transcribe(str(path), config=config)

    if result.status == aai.TranscriptStatus.error:
        raise TranscriptionError(f"Transcription failed: {result.error}")

    turns = [
        Turn(speaker=f"Speaker {u.speaker}", text=u.text, start_ms=u.start, end_ms=u.end)
        for u in (result.utterances or [])
    ]
    logger.info("Got %d turns from %d speakers", len(turns), len({t.speaker for t in turns}))
    return Transcript(source=TranscriptSource.AUDIO, turns=turns)
