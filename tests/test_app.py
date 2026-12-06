"""Smoke tests for the Streamlit app, with the pipeline and Jira faked (no API calls)."""

from pathlib import Path

import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

import meeting_to_ticket.integrations.jira as jira  # noqa: E402
import meeting_to_ticket.pipeline as pipeline  # noqa: E402
from meeting_to_ticket.pipeline import PipelineResult  # noqa: E402
from meeting_to_ticket.schemas import (  # noqa: E402
    SpeakerGuess, SpeakerMap, Ticket, TicketList, Transcript, TranscriptSource, Turn,
)

APP = str(Path(__file__).parent.parent / "app.py")

TICKETS = TicketList(tickets=[
    Ticket(title="Fix coupon crash", description="Two codes crash checkout.", assignee="Rahul",
           due="Friday", priority="High", source_quote="I'll fix the double-coupon crash."),
    Ticket(title="Update FAQ", description="New return policy.", assignee="Neha",
           due=None, priority=None, source_quote="I can take that."),
])


def _fake_result(generic: bool) -> PipelineResult:
    speaker = "Speaker A" if generic else "Priya"
    transcript = Transcript(source=TranscriptSource.VTT, turns=[Turn(speaker=speaker, text="Hello.")])
    speaker_map = (SpeakerMap(speakers=[SpeakerGuess(label="Speaker A", name=None, evidence="never named")])
                   if generic else None)
    return PipelineResult(transcript=transcript, named_transcript=transcript, speaker_map=speaker_map, tickets=TICKETS)


def _html(at: AppTest) -> str:
    """All markdown on the page joined together (the custom parts of the UI are HTML in markdown)."""
    return "\n".join(m.value for m in at.markdown)


@pytest.fixture(autouse=True)
def empty_team(monkeypatch, tmp_path):
    """Never read or write the real team.json during tests."""
    monkeypatch.setenv("TEAM_FILE", str(tmp_path / "team.json"))


@pytest.fixture
def fakes(monkeypatch):
    calls = {"jira": []}

    def fake_create(tickets, dry_run=False, team=None):
        calls["jira"].append((len(tickets), dry_run))
        return [(t, "DRY-RUN" if dry_run else f"MTT-{i}") for i, t in enumerate(tickets, start=1)]

    monkeypatch.setattr(jira, "create_tickets", fake_create)
    return calls


def _process(monkeypatch, generic: bool) -> AppTest:
    monkeypatch.setattr(pipeline, "run_pipeline", lambda path, **kw: _fake_result(generic))
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.sidebar.button[0].click().run()   # "Process meeting" with the default sample
    assert not at.exception
    return at


def test_intro_page_loads():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "Turn a meeting into reviewed Jira tickets." in _html(at)


def _set_jira_env(monkeypatch):
    for name in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY"):
        monkeypatch.setenv(name, "x")


def test_preview_opens_and_sends_nothing(monkeypatch, fakes):
    _set_jira_env(monkeypatch)
    at = _process(monkeypatch, generic=False)
    page = _html(at)
    assert "m2t-wave" in page and "tickets found" in page
    assert len(at.text_input) == 0  # names already present, so no speaker step

    next(b for b in at.button if b.label == "Preview 2 tickets").click().run()
    assert not at.exception
    assert fakes["jira"] == []  # previewing sends nothing
    assert _html(at).count('class="m2t-pv"') == 2
    assert not next(b for b in at.button if b.label == "Create 2 tickets in Jira").disabled


# In a browser, a click inside a pop-up re-runs just the pop-up. The test runner only copies
# that from Streamlit 1.68, so on older versions this one test is skipped (the app still works).
@pytest.mark.skipif(tuple(int(x) for x in st.__version__.split(".")[:2]) < (1, 68),
                    reason="AppTest replays clicks inside st.dialog from Streamlit 1.68")
def test_create_from_the_preview_sends_to_jira(monkeypatch, fakes):
    _set_jira_env(monkeypatch)
    at = _process(monkeypatch, generic=False)
    next(b for b in at.button if b.label == "Preview 2 tickets").click().run()
    next(b for b in at.button if b.label == "Create 2 tickets in Jira").click().run()
    assert not at.exception
    assert fakes["jira"] == [(2, False)]
    assert "Created 2 of 2 tickets in Jira." in _html(at)


def test_create_is_disabled_without_jira_settings(monkeypatch, fakes):
    for name in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY"):
        monkeypatch.delenv(name, raising=False)
    at = _process(monkeypatch, generic=False)
    next(b for b in at.button if b.label == "Preview 2 tickets").click().run()
    create = next(b for b in at.button if b.label == "Create 2 tickets in Jira")
    assert create.disabled
    assert any("Jira is not set up yet" in w.value for w in at.warning)


def test_generic_speakers_show_the_name_form(monkeypatch, fakes):
    at = _process(monkeypatch, generic=True)
    assert len(at.text_input) == 1, "speaker name box should appear for 'Speaker A' labels"
    assert at.text_input[0].value == ""
    assert "Needs a name" in _html(at)
