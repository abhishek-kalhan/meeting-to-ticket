import json

import pytest
from pydantic import ValidationError

from meeting_to_ticket.llm import apply_names
from meeting_to_ticket.schemas import SpeakerGuess, SpeakerMap, Ticket, Transcript, TranscriptSource, Turn
from meeting_to_ticket.sources import UnsupportedInputError, load_transcript


def _transcript(*speakers: str) -> Transcript:
    return Transcript(source=TranscriptSource.AUDIO, turns=[Turn(speaker=s, text="hi") for s in speakers])


def test_generic_speaker_detection():
    assert _transcript("Speaker A", "Speaker B").has_generic_speakers()
    assert not _transcript("Speaker A", "Priya").has_generic_speakers()
    assert not Transcript(source=TranscriptSource.AUDIO).has_generic_speakers()


def test_ticket_rejects_unknown_priority():
    with pytest.raises(ValidationError):
        Ticket(title="Fix bug", description="d", assignee=None, due=None, priority="Urgent", source_quote="q")


def test_apply_names_only_uses_confident_guesses():
    speaker_map = SpeakerMap(speakers=[
        SpeakerGuess(label="Speaker A", name="Priya", evidence="addressed by name"),
        SpeakerGuess(label="Speaker B", name=None, evidence="no clue"),
    ])
    named = apply_names(_transcript("Speaker A", "Speaker B"), speaker_map)
    assert [t.speaker for t in named.turns] == ["Priya", "Speaker B"]


def test_load_plain_turn_list_json(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(json.dumps([{"speaker": "Speaker A", "text": "hello", "start_ms": 0, "end_ms": 10}]))
    transcript = load_transcript(path)
    assert transcript.source == TranscriptSource.JSON
    assert transcript.turns[0].text == "hello"


def test_load_rejects_unsupported_file(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("hello")
    with pytest.raises(UnsupportedInputError):
        load_transcript(path)


def test_load_missing_file():
    with pytest.raises(FileNotFoundError):
        load_transcript("does/not/exist.vtt")
