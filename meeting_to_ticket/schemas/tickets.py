"""The ticket shape Claude must fill in, and Jira will receive."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Priority(str, Enum):
    """Matches Jira's default priority names."""

    HIGHEST = "Highest"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Ticket(BaseModel):
    title: str = Field(description="Short action, starting with a verb")
    description: str = Field(description="1-2 sentences of context from the meeting")
    assignee: str | None = Field(description="Person who owns it, or null if unclear")
    due: str | None = Field(description="Deadline exactly as said, e.g. 'Friday', or null")
    priority: Priority | None = Field(description="Only if stated or clearly implied, else null")
    source_quote: str = Field(description="The exact line from the transcript that created this ticket")


class TicketList(BaseModel):
    tickets: list[Ticket]
