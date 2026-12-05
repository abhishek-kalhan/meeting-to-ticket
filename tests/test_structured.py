"""Tests for the forced-tool-use + retry logic, using a fake client (no API calls, no cost)."""

from types import SimpleNamespace

import pytest

from meeting_to_ticket.llm import StructuredOutputError, call_with_schema, extract_tickets
from meeting_to_ticket.llm.structured import schema_for_tool
from meeting_to_ticket.schemas import TicketList, Transcript, TranscriptSource, Turn

VALID_TICKET = {
    "title": "Fix coupon crash",
    "description": "Payment page crashes with two codes.",
    "assignee": "Rahul",
    "due": "Friday",
    "priority": "High",
    "source_quote": "I'll fix the double-coupon crash.",
}


class FakeClient:
    """Returns the queued tool inputs one per call, and records every request."""

    def __init__(self, *tool_inputs):
        self._inputs = list(tool_inputs)
        self.calls = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        block = SimpleNamespace(type="tool_use", id=f"tool_{len(self.calls)}", name="save_tickets",
                                input=self._inputs.pop(0))
        return SimpleNamespace(content=[block])


def _call(client, retries=3):
    return call_with_schema(prompt="p", schema=TicketList, tool_name="save_tickets",
                            tool_description="d", client=client, model="test-model", max_retries=retries)


def test_valid_first_try():
    client = FakeClient({"tickets": [VALID_TICKET]})
    result = _call(client)
    assert result.tickets[0].assignee == "Rahul"
    assert len(client.calls) == 1
    assert client.calls[0]["tool_choice"] == {"type": "tool", "name": "save_tickets"}


def test_retries_with_error_feedback_then_succeeds():
    bad = {"tickets": [{**VALID_TICKET, "priority": "Urgent"}]}
    client = FakeClient(bad, {"tickets": [VALID_TICKET]})
    result = _call(client)
    assert len(result.tickets) == 1
    assert len(client.calls) == 2
    feedback = client.calls[1]["messages"][-1]["content"][0]
    assert feedback["type"] == "tool_result"
    assert feedback["is_error"] is True
    assert feedback["tool_use_id"] == "tool_1"


def test_gives_up_after_max_retries():
    bad = {"tickets": [{"title": "missing fields"}]}
    client = FakeClient(bad, bad)
    with pytest.raises(StructuredOutputError):
        _call(client, retries=2)


def test_tool_schema_has_no_refs():
    schema = schema_for_tool(TicketList)
    assert "$defs" not in str(schema) and "$ref" not in str(schema)
    assert schema["properties"]["tickets"]["items"]["properties"]["title"]["type"] == "string"


def test_empty_transcript_skips_the_api():
    client = FakeClient()
    assert extract_tickets(Transcript(source=TranscriptSource.VTT), client=client).tickets == []
    assert client.calls == []


def test_extraction_sends_transcript_text():
    client = FakeClient({"tickets": []})
    transcript = Transcript(source=TranscriptSource.VTT, turns=[Turn(speaker="Priya", text="Rahul, fix it.")])
    extract_tickets(transcript, client=client)
    assert "Priya: Rahul, fix it." in client.calls[0]["messages"][0]["content"]
