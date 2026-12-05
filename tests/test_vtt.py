from pathlib import Path

from meeting_to_ticket.schemas import TranscriptSource
from meeting_to_ticket.sources import parse_vtt, read_vtt

SAMPLE = Path(__file__).parent.parent / "samples" / "meeting1_teams.vtt"


def test_sample_teams_file_merges_split_cues_into_31_turns():
    transcript = read_vtt(SAMPLE)
    assert transcript.source == TranscriptSource.VTT
    assert len(transcript.turns) == 31  # 32 script lines; Priya speaks twice in a row near the end
    assert transcript.speakers == ["Priya Mehta", "Rahul Verma", "Neha Kapoor"]
    assert not transcript.has_generic_speakers()


def test_teams_voice_tags_and_timestamps():
    vtt = """WEBVTT

1
00:00:01.200 --> 00:00:03.500
<v Priya Mehta>Okay, let's start.</v>
"""
    turn = parse_vtt(vtt).turns[0]
    assert turn.speaker == "Priya Mehta"
    assert turn.text == "Okay, let's start."
    assert (turn.start_ms, turn.end_ms) == (1200, 3500)


def test_consecutive_cues_from_same_speaker_are_merged():
    vtt = """WEBVTT

00:00:01.000 --> 00:00:02.000
<v Rahul Verma>First part.</v>

00:00:02.100 --> 00:00:03.000
<v Rahul Verma>Second part.</v>

00:00:03.100 --> 00:00:04.000
<v Neha Kapoor>Reply.</v>
"""
    turns = parse_vtt(vtt).turns
    assert [t.speaker for t in turns] == ["Rahul Verma", "Neha Kapoor"]
    assert turns[0].text == "First part. Second part."
    assert turns[0].end_ms == 3000


def test_zoom_style_speaker_prefix_and_multiline_text():
    vtt = """WEBVTT

1
00:00:05.000 --> 00:00:08.000
Priya Mehta: This line wraps
onto a second line.
"""
    turn = parse_vtt(vtt).turns[0]
    assert turn.speaker == "Priya Mehta"
    assert turn.text == "This line wraps onto a second line."


def test_windows_line_endings_and_unknown_speaker():
    vtt = "WEBVTT\r\n\r\n00:00:01.000 --> 00:00:02.000\r\nNo speaker here\r\n"
    turn = parse_vtt(vtt).turns[0]
    assert turn.speaker == "Unknown"
    assert turn.text == "No speaker here"
