import os
import requests
from dotenv import load_dotenv
from ..schemas import Ticket
from .team import TeamMember, find_member, load_team

load_dotenv()


def _adf(paragraphs: list[str]) -> dict:
    """Plain text lines -> Atlassian Document Format"""
    return {
        "type": "doc",
        "version" : 1,
        "content": [
            {"type": "paragraph", "content": [{"type" : "text", "text": p}]}
            for p in paragraphs if p
        ],
    }

def _auth() -> tuple[str, str]:
    return (os.getenv("JIRA_EMAIL"), os.getenv("JIRA_API_TOKEN"))


_account_ids: dict[str, str | None] = {}  # email -> Jira account ID, so each email is looked up once


def find_account_id(email: str) -> str | None:
    """Jira assigns by account ID, not email. Ask Jira which account owns this email."""
    key = email.strip().lower()
    if key in _account_ids:
        return _account_ids[key]
    response = requests.get(
        f'{os.getenv("JIRA_BASE_URL")}/rest/api/3/user/search',
        params={"query": key},
        auth=_auth(),
        headers={"Accept": "application/json"},
        timeout=30,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Jira user search error {response.status_code} : {response.text}")
    users = [u for u in response.json() if u.get("accountType") == "atlassian"]
    # Prefer the exact email. Some sites hide emails, so accept a single result as well.
    exact = [u for u in users if (u.get("emailAddress") or "").lower() == key]
    match = exact[0] if exact else (users[0] if len(users) == 1 else None)
    _account_ids[key] = match["accountId"] if match else None
    return _account_ids[key]


def resolve_assignee(ticket: Ticket, team: list[TeamMember]) -> tuple[TeamMember | None, str | None]:
    """Meeting name -> team member -> Jira account ID. Either part can be None."""
    member = find_member(team, ticket.assignee)
    if member is None or not member.email:
        return member, None
    return member, find_account_id(member.email)


def build_payload(ticket: Ticket, project_key: str, account_id: str | None = None) -> dict:
    """Ticket -> the JSON body JIRA expects"""
    details = [
        ticket.description,
        f"Assignee (from meeting): {ticket.assignee or 'unassigned'}",
        f"Due (as said): {ticket.due or 'not stated'}",
        f'Source quote: "{ticket.source_quote}"', 
    ]
    fields = {
        "project": {"key": project_key},
        "summary": ticket.title,
        "issuetype": {"name": "Task"},
        "description": _adf(details),
        "labels": ["meeting-to-ticket"],
    }
    if ticket.priority:
        fields["priority"] = {"name": ticket.priority.value}
    if account_id:
        fields["assignee"] = {"accountId": account_id}
    return {"fields": fields}

def _post_issue(payload: dict) -> requests.Response:
    return requests.post(
        f'{os.getenv("JIRA_BASE_URL")}/rest/api/3/issue',
        json=payload,
        auth=_auth(),
        headers={"Accept": "application/json"},
        timeout=30,
    )


def create_issue(ticket: Ticket, dry_run: bool=False, team: list[TeamMember] | None = None) -> str:
    account_id = None
    if team and not dry_run:
        try:
            _, account_id = resolve_assignee(ticket, team)
        except Exception as err:  # a failed lookup should not stop the ticket being created
            print(f"Could not look up assignee for '{ticket.title}': {err}")
    payload = build_payload(ticket, os.getenv("JIRA_PROJECT_KEY"), account_id)
    if dry_run:
        print("DRY RUN, would create: ", payload["fields"]["summary"])
        return "DRY-RUN"

    response = _post_issue(payload)
    if response.status_code == 400 and account_id and "assignee" in response.text:
        # e.g. the person has no access to this project. Create it unassigned rather than not at all.
        print(f"Jira refused the assignee for '{ticket.title}', creating it unassigned.")
        payload["fields"].pop("assignee")
        response = _post_issue(payload)
    if response.status_code != 201:
        raise RuntimeError(f"Jira error {response.status_code} : {response.text}")
    return response.json()["key"]

def create_tickets(tickets: list[Ticket], dry_run: bool=False,
                   team: list[TeamMember] | None = None) -> list[tuple[Ticket, str]]:
    """Create every ticket. Assignees are matched through the team list (team.json by default)."""
    team = load_team() if team is None else team
    results = []
    for ticket in tickets:
        try:
            key = create_issue(ticket, dry_run=dry_run, team=team)
        except Exception as err:
            key = f"FAILED: {err}"
        results.append((ticket, key))
    return results