import os
import requests
from dotenv import load_dotenv
from ..schemas import Ticket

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

def build_payload(ticket: Ticket, project_key: str) -> dict:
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
    return {"fields": fields}

def create_issue(ticket: Ticket, dry_run: bool=False) -> str:
    payload = build_payload(ticket, os.getenv("JIRA_PROJECT_KEY"))
    if dry_run:
        print("DRY RUN, would create: ", payload["fields"]["summary"])
        return "DRY-RUN"

    response = requests.post(
        f'{os.getenv("JIRA_BASE_URL")}/rest/api/3/issue',
        json=payload,
        auth=(os.getenv("JIRA_EMAIL"), os.getenv("JIRA_API_TOKEN")),
        headers={"Accept": "application/json"},
        timeout=30,
    )
    if response.status_code != 201:
        raise RuntimeError(f"Jira error {response.status_code} : {response.text}")
    return response.json()["key"]

def create_tickets(tickets: list[Ticket], dry_run: bool=False) -> list[tuple[Ticket, str]]:
    """Create every ticket"""
    results = []
    for ticket in tickets:
        try:
            key = create_issue(ticket, dry_run=dry_run)
        except Exception as err:
            key = f"FAILED: {err}"
        results.append((ticket, key))
    return results