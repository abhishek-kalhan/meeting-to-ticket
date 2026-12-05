"""WebVTT transcript (Teams / Zoom / Meet export) -> Transcript.

Supports two common speaker styles:
  Teams:  <v Priya Mehta>Okay, let's start.</v>
  Zoom:   Priya Mehta: Okay, let's start.

Meeting tools split long speeches into several cues, so consecutive cues from the
same speaker are merged back into one turn.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..schemas import Transcript, TranscriptSource, Turn

TIMESTAMP_LINE = re.compile(
    r"(?P<start>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})\s+-->\s+(?P<end>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})"
)
VOICE_TAG = re.compile(r"<v(?:\.[^\s>]+)?\s+([^>]+)>(.*?)(?:</v>|$)", re.DOTALL)
ZOOM_SPEAKER = re.compile(r"^([^:<>]{1,60}):\s+(.+)$", re.DOTALL)
ANY_TAG = re.compile(r"</?[^>]+>")

UNKNOWN_SPEAKER = "Unknown"


def read_vtt(path: str | Path) -> Transcript:
    return parse_vtt(Path(path).read_text(encoding="utf-8-sig"))


def parse_vtt(text: str) -> Transcript:
    cues = [cue for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")) if (cue := _parse_cue(block))]
    return Transcript(source=TranscriptSource.VTT, turns=_merge_same_speaker(cues))


def _parse_cue(block: str) -> Turn | None:
    """One block = optional cue id, a timestamp line, then one or more text lines."""
    lines = [line.strip() for line in block.strip().split("\n") if line.strip()]
    for i, line in enumerate(lines):
        match = TIMESTAMP_LINE.search(line)
        if match:
            body = " ".join(lines[i + 1:])
            if not body:
                return None
            speaker, spoken = _split_speaker(body)
            return Turn(
                speaker=speaker,
                text=spoken,
                start_ms=_to_ms(match["start"]),
                end_ms=_to_ms(match["end"]),
            )
    return None  # header ("WEBVTT"), NOTE or STYLE blocks


def _split_speaker(body: str) -> tuple[str, str]:
    voice = VOICE_TAG.search(body)
    if voice:
        return voice.group(1).strip(), ANY_TAG.sub("", voice.group(2)).strip()
    clean = ANY_TAG.sub("", body).strip()
    zoom = ZOOM_SPEAKER.match(clean)
    if zoom:
        return zoom.group(1).strip(), zoom.group(2).strip()
    return UNKNOWN_SPEAKER, clean


def _merge_same_speaker(cues: list[Turn]) -> list[Turn]:
    merged: list[Turn] = []
    for cue in cues:
        if merged and merged[-1].speaker == cue.speaker:
            last = merged[-1]
            merged[-1] = last.model_copy(update={"text": f"{last.text} {cue.text}", "end_ms": cue.end_ms})
        else:
            merged.append(cue)
    return merged


def _to_ms(stamp: str) -> int:
    """'00:01:02.500' or '01:02.500' -> milliseconds."""
    parts = stamp.replace(",", ".").split(":")
    hours = int(parts[0]) if len(parts) == 3 else 0
    minutes = int(parts[-2])
    seconds = float(parts[-1])
    return int(round((hours * 3600 + minutes * 60 + seconds) * 1000))
