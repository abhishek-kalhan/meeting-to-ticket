"""The full flow, in one place: input file -> transcript -> speaker names -> tickets.

Both the command line (main.py) and the Streamlit app (app.py, Day 5) call this,
so the logic is never duplicated.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from .llm import apply_names, extract_tickets, identify_speakers
from .schemas import SpeakerMap, TicketList, Transcript
from .sources import load_transcript, save_transcript

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    transcript: Transcript             # as received from the source
    named_transcript: Transcript       # with real names where Claude was confident
    speaker_map: SpeakerMap | None     # None when names were already present
    tickets: TicketList


def run_pipeline(
    input_path: str | Path,
    *,
    speakers_expected: int | None = None,
    identify_names: bool = True,
) -> PipelineResult:
    transcript = load_transcript(input_path, speakers_expected=speakers_expected)
    logger.info("Loaded %d turns from %s (%s)", len(transcript.turns), input_path, transcript.source.value)

    speaker_map = None
    named = transcript
    if identify_names and transcript.has_generic_speakers():
        speaker_map = identify_speakers(transcript)
        named = apply_names(transcript, speaker_map)

    tickets = extract_tickets(named)
    return PipelineResult(transcript=transcript, named_transcript=named, speaker_map=speaker_map, tickets=tickets)


def save_result(result: PipelineResult, out_dir: str | Path, stem: str) -> dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "transcript": save_transcript(result.named_transcript, out_dir / f"{stem}_transcript.json"),
        "tickets": out_dir / f"{stem}_tickets.json",
    }
    paths["tickets"].write_text(result.tickets.model_dump_json(indent=2), encoding="utf-8")
    if result.speaker_map:
        paths["speakers"] = out_dir / f"{stem}_speakers.json"
        paths["speakers"].write_text(result.speaker_map.model_dump_json(indent=2), encoding="utf-8")
    return paths
