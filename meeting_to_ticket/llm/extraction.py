"""Transcript -> validated list of tickets."""

from __future__ import annotations

import logging
from typing import Any

from ..schemas import TicketList, Transcript
from .prompts import EXTRACTION_PROMPT
from .structured import call_with_schema

logger = logging.getLogger(__name__)


def extract_tickets(transcript: Transcript, *, client: Any | None = None) -> TicketList:
    if not transcript.turns:
        return TicketList(tickets=[])

    tickets = call_with_schema(
        prompt=EXTRACTION_PROMPT.format(transcript=transcript.as_text()),
        schema=TicketList,
        tool_name="save_tickets",
        tool_description="Save the action items extracted from the meeting.",
        client=client,
    )
    logger.info("Extracted %d tickets", len(tickets.tickets))
    return tickets
