"""The waveform is pure string-building, so it can be tested without Streamlit running."""

from meeting_to_ticket.schemas import Ticket, Transcript, TranscriptSource, Turn
from ui.palette import NEEDS_NAME_TONES
from ui.waveform import speaker_colours, ticket_turn_index, waveform_html

TRANSCRIPT = Transcript(source=TranscriptSource.VTT, turns=[
    Turn(speaker="Priya", text="Rahul, where are we on the checkout bug?"),
    Turn(speaker="Rahul", text="Yes, Friday works. I'll fix the double-coupon crash and add tests."),
    Turn(speaker="Speaker C", text="I can take the FAQ page."),
])


def _ticket(quote: str) -> Ticket:
    return Ticket(title="t", description="d", assignee=None, due=None, priority=None, source_quote=quote)


def test_ticket_is_found_in_its_turn_even_with_a_name_prefix():
    assert ticket_turn_index(TRANSCRIPT, _ticket("I'll fix the double-coupon crash")) == 1
    assert ticket_turn_index(TRANSCRIPT, _ticket("Rahul: Yes, Friday works.")) == 1
    assert ticket_turn_index(TRANSCRIPT, _ticket("Something nobody said")) is None


def test_unnamed_speakers_are_amber_and_named_ones_are_not():
    colours = speaker_colours(TRANSCRIPT)
    assert colours["Speaker C"] in NEEDS_NAME_TONES
    assert colours["Priya"] not in NEEDS_NAME_TONES


def test_one_marker_per_ticket_that_was_found():
    html = waveform_html(TRANSCRIPT, [_ticket("double-coupon crash"), _ticket("FAQ page"), _ticket("no match")])
    assert html.count('class="m2t-marker"') == 2
    assert waveform_html(Transcript(source=TranscriptSource.VTT)) == ""
