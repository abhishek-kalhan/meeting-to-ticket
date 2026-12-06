"""The team list: who is who, so a name said in a meeting ("Rahul") can become a Jira assignee.

team.json holds real email addresses, so it is git-ignored. team.example.json shows the format.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from pydantic import BaseModel, Field

DEFAULT_TEAM_FILE = Path("team.json")


class TeamMember(BaseModel):
    name: str                                         # full name, e.g. "Rahul Verma"
    email: str | None = None                          # the email they use to log in to Jira
    aliases: list[str] = Field(default_factory=list)  # other names people use, e.g. ["RV"]


def team_file() -> Path:
    return Path(os.getenv("TEAM_FILE") or DEFAULT_TEAM_FILE)


def load_team(path: str | Path | None = None) -> list[TeamMember]:
    """Read the team list. A missing file just means nobody can be auto-assigned yet."""
    path = Path(path) if path else team_file()
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [TeamMember.model_validate(m) for m in data]


def save_team(team: list[TeamMember], path: str | Path | None = None) -> Path:
    path = Path(path) if path else team_file()
    path.write_text(json.dumps([m.model_dump() for m in team], indent=2), encoding="utf-8")
    return path


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def find_member(team: list[TeamMember], said_name: str | None) -> TeamMember | None:
    """Match a name from the meeting to one team member.

    Tries, in order: full name, an alias, then first name. Returns None when nothing matches
    or when two people share the first name, because guessing the wrong person is worse
    than leaving a ticket unassigned.
    """
    if not said_name or not said_name.strip():
        return None
    wanted = _norm(said_name)

    for member in team:
        if _norm(member.name) == wanted or wanted in {_norm(a) for a in member.aliases}:
            return member

    first = wanted.split()[0]
    by_first = [m for m in team if _norm(m.name).split()[0] == first]
    return by_first[0] if len(by_first) == 1 else None
